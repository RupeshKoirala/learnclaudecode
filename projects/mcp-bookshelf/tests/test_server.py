"""Drives server.py the way an MCP client does: over a subprocess pipe.

Run from the project folder:

    python3 -m unittest -v
    python3 -m unittest -v tests.test_server.Mission1Framing
"""
import json
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPLY_TIMEOUT = 3  # seconds to wait for one line from the server

LEGACY = "2025-11-25"
MODERN = "2026-07-28"
META_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CLIENT_CAPS = "io.modelcontextprotocol/clientCapabilities"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"


def modern_meta(version=MODERN, caps=True):
    meta = {META_VERSION: version}
    return {**meta, META_CLIENT_CAPS: {}} if caps else meta


class ServerCase(unittest.TestCase):
    """Starts a fresh server with a private copy of the data file for each test."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bookshelf-"))
        self.db = self.tmp / "books.json"
        shutil.copy(ROOT / "data" / "books.json", self.db)
        self.proc = subprocess.Popen(
            [sys.executable, str(ROOT / "server.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1, cwd=self.tmp,
            env={**os.environ, "BOOKSHELF_DB": str(self.db)},
        )
        self.lines = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        threading.Thread(target=self.proc.stderr.read, daemon=True).start()
        self.next_id = 0

    def _pump(self):
        for line in self.proc.stdout:
            self.lines.put(line)
        self.lines.put(None)  # stdout closed

    def tearDown(self):
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.proc.stderr.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def send_raw(self, text):
        try:
            self.proc.stdin.write(text + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            self.fail("the server process has exited; it must keep reading until stdin closes")

    def read(self):
        try:
            line = self.lines.get(timeout=REPLY_TIMEOUT)
        except queue.Empty:
            self.fail(f"no reply within {REPLY_TIMEOUT}s (did you flush stdout?)")
        if line is None:
            self.fail("the server closed stdout before replying")
        self.assertNotIn("\n", line.rstrip("\n"))
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            self.fail(f"stdout carried a line that is not JSON: {line!r}. Logs belong on stderr.")
        self.assertEqual(msg.get("jsonrpc"), "2.0", msg)
        return msg

    def request(self, method, params=None, msg_id=None):
        if msg_id is None:
            self.next_id += 1
            msg_id = self.next_id
        msg = {"jsonrpc": "2.0", "id": msg_id, "method": method}
        self.send_raw(json.dumps(msg if params is None else {**msg, "params": params}))
        reply = self.read()
        self.assertEqual(reply.get("id"), msg_id, reply)
        return reply

    def result(self, method, params=None):
        reply = self.request(method, params)
        self.assertIn("result", reply, f"expected a result, got {reply}")
        return reply["result"]

    def error(self, method, params=None):
        reply = self.request(method, params)
        self.assertIn("error", reply, f"expected an error, got {reply}")
        self.assertNotIn("result", reply)
        return reply["error"]

    def call(self, name, arguments, meta=None):
        params = {"name": name, "arguments": arguments}
        return self.result("tools/call", params if meta is None else {**params, "_meta": meta})

    def text(self, result):
        self.assertIsInstance(result.get("content"), list, result)
        self.assertTrue(result["content"], "content must not be empty")
        for block in result["content"]:
            self.assertEqual(block.get("type"), "text", block)
        return "\n".join(block["text"] for block in result["content"])

    def books_on_disk(self):
        return {b["id"]: b for b in json.loads(self.db.read_text(encoding="utf-8"))}


class Mission1Framing(ServerCase):
    def test_ping_gets_an_empty_result(self):
        self.assertEqual(self.request("ping"), {"jsonrpc": "2.0", "id": 1, "result": {}})

    def test_string_ids_are_echoed_unchanged(self):
        self.assertEqual(self.request("ping", msg_id="abc-1")["id"], "abc-1")

    def test_notification_gets_no_reply(self):
        self.send_raw(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertEqual(self.request("ping", msg_id=7)["id"], 7)

    def test_blank_lines_are_ignored(self):
        self.send_raw("")
        self.send_raw("   ")
        self.assertEqual(self.request("ping", msg_id=3)["id"], 3)

    def test_bad_json_gets_a_parse_error_and_the_server_survives(self):
        self.send_raw("this is not json")
        reply = self.read()
        self.assertIsNone(reply.get("id"))
        self.assertEqual(reply["error"]["code"], -32700)
        self.assertEqual(self.request("ping", msg_id=2)["id"], 2)

    def test_unknown_method_is_method_not_found(self):
        self.assertEqual(self.error("books/teleport")["code"], -32601)

    def test_exits_cleanly_when_stdin_closes(self):
        self.request("ping")
        self.proc.stdin.close()
        self.assertEqual(self.proc.wait(timeout=3), 0)


class Mission2Handshake(ServerCase):
    def initialize(self, version):
        return self.result("initialize", {
            "protocolVersion": version,
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "0"},
        })

    def test_initialize_echoes_a_supported_version(self):
        self.assertEqual(self.initialize(LEGACY)["protocolVersion"], LEGACY)

    def test_initialize_answers_an_unknown_version_with_its_own(self):
        self.assertEqual(self.initialize("1999-01-01")["protocolVersion"], LEGACY)

    def test_initialize_declares_tools_and_identity(self):
        result = self.initialize(LEGACY)
        self.assertIsInstance(result["capabilities"].get("tools"), dict)
        self.assertEqual(result["serverInfo"]["name"], "bookshelf")
        self.assertIsInstance(result["serverInfo"]["version"], str)

    def test_full_startup_sequence(self):
        self.initialize(LEGACY)
        self.send_raw(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIn("tools", self.result("tools/list"))


class Mission3SearchTool(ServerCase):
    def tool(self, name):
        tools = {t["name"]: t for t in self.result("tools/list")["tools"]}
        self.assertIn(name, tools)
        return tools[name]

    def test_search_books_is_listed_with_a_schema(self):
        tool = self.tool("search_books")
        self.assertTrue(tool.get("description", "").strip())
        schema = tool["inputSchema"]
        self.assertEqual(schema["type"], "object")
        self.assertEqual(schema["properties"]["query"]["type"], "string")
        self.assertIn("query", schema["required"])
        self.assertNotIn("status", schema.get("required", []))

    def test_search_matches_title_and_tags(self):
        result = self.call("search_books", {"query": "train"})
        text = self.text(result)
        self.assertIs(result.get("isError"), False)
        self.assertIn("b04", text)
        self.assertIn("b12", text)
        self.assertIn("Notes from a Slow Train", text)
        self.assertNotIn("b01", text)

    def test_search_ignores_case_and_matches_authors(self):
        text = self.text(self.call("search_books", {"query": "BRENWICK"}))
        self.assertIn("b02", text)
        self.assertIn("b07", text)
        self.assertNotIn("b03", text)

    def test_every_word_must_match(self):
        text = self.text(self.call("search_books", {"query": "engineering memoir"}))
        self.assertIn("b07", text)
        self.assertNotIn("b02", text)
        self.assertNotIn("b12", text)

    def test_status_filter(self):
        text = self.text(self.call("search_books", {"query": "engineering", "status": "unread"}))
        self.assertIn("b03", text)
        self.assertIn("b07", text)
        self.assertNotIn("b02", text)
        self.assertNotIn("b10", text)

    def test_no_match_is_a_normal_result(self):
        result = self.call("search_books", {"query": "zeppelin"})
        self.assertIs(result.get("isError"), False)
        self.assertNotRegex(self.text(result), r"\bb\d\d\b")

    def test_missing_query_is_a_tool_error_not_a_protocol_error(self):
        result = self.call("search_books", {})
        self.assertIs(result.get("isError"), True)
        self.assertTrue(self.text(result).strip())

    def test_unknown_tool_is_a_protocol_error(self):
        err = self.error("tools/call", {"name": "burn_books", "arguments": {}})
        self.assertEqual(err["code"], -32602)


class Mission4SetStatus(ServerCase):
    def test_both_tools_are_listed(self):
        tools = {t["name"]: t for t in self.result("tools/list")["tools"]}
        self.assertIn("search_books", tools)
        schema = tools["set_status"]["inputSchema"]
        self.assertEqual(sorted(schema["required"]), ["book_id", "status"])
        self.assertEqual(sorted(schema["properties"]["status"]["enum"]),
                         ["finished", "reading", "unread"])

    def test_set_status_writes_the_data_file(self):
        before = self.books_on_disk()
        result = self.call("set_status", {"book_id": "b03", "status": "finished"})
        self.assertIs(result.get("isError"), False)
        self.assertIn("b03", self.text(result))
        after = self.books_on_disk()
        self.assertEqual(after["b03"]["status"], "finished")
        self.assertEqual({**after, "b03": before["b03"]}, before, "only b03 may change")

    def test_search_sees_the_change(self):
        self.call("set_status", {"book_id": "b04", "status": "reading"})
        text = self.text(self.call("search_books", {"query": "trains", "status": "reading"}))
        self.assertIn("b04", text)

    def test_invalid_status_is_a_tool_error_and_changes_nothing(self):
        before = self.db.read_text(encoding="utf-8")
        result = self.call("set_status", {"book_id": "b03", "status": "burned"})
        self.assertIs(result.get("isError"), True)
        self.assertEqual(self.db.read_text(encoding="utf-8"), before)

    def test_unknown_book_is_a_tool_error(self):
        result = self.call("set_status", {"book_id": "b99", "status": "reading"})
        self.assertIs(result.get("isError"), True)
        self.assertIn("b99", self.text(result))


class Mission5Wiring(unittest.TestCase):
    """Checks the two config files you write; no server needed."""

    def load(self, relative):
        path = ROOT / relative
        self.assertTrue(path.is_file(), f"{relative} does not exist yet")
        return json.loads(path.read_text(encoding="utf-8"))

    def test_mcp_json_registers_the_server_portably(self):
        entry = self.load(".mcp.json")["mcpServers"]["bookshelf"]
        self.assertIn(entry.get("type", "stdio"), ("stdio",))
        self.assertIn("python", entry["command"])
        joined = " ".join(entry.get("args", []))
        self.assertIn("server.py", joined)
        self.assertIn("${CLAUDE_PROJECT_DIR", joined, "do not hardcode your own home folder")
        self.assertNotIn(str(Path.home()), json.dumps(entry))

    def test_permissions_allow_reading_and_ask_before_writing(self):
        perms = self.load(".claude/settings.json")["permissions"]
        allow, ask = perms.get("allow", []), perms.get("ask", [])
        self.assertIn("mcp__bookshelf__search_books", allow)
        self.assertIn("mcp__bookshelf__set_status", ask)
        for too_wide in ("mcp__bookshelf", "mcp__bookshelf__*", "mcp__bookshelf__set_status"):
            self.assertNotIn(too_wide, allow, f"{too_wide} would allow the writing tool")


class Mission6ModernEra(ServerCase):
    def test_discover_describes_the_server(self):
        result = self.result("server/discover", {"_meta": modern_meta()})
        self.assertEqual(result["resultType"], "complete")
        self.assertIn(MODERN, result["supportedVersions"])
        self.assertIsInstance(result["capabilities"].get("tools"), dict)
        self.assertEqual(result["_meta"][META_SERVER_INFO]["name"], "bookshelf")
        self.assertIsInstance(result["ttlMs"], int)
        self.assertGreaterEqual(result["ttlMs"], 0)
        self.assertIn(result["cacheScope"], ("public", "private"))

    def test_modern_tools_list_carries_cache_hints(self):
        result = self.result("tools/list", {"_meta": modern_meta()})
        self.assertEqual(result["resultType"], "complete")
        self.assertIn("search_books", [t["name"] for t in result["tools"]])
        self.assertIsInstance(result["ttlMs"], int)
        self.assertIn(result["cacheScope"], ("public", "private"))

    def test_modern_tool_call_needs_no_handshake(self):
        result = self.call("search_books", {"query": "bread"}, meta=modern_meta())
        self.assertEqual(result["resultType"], "complete")
        self.assertIs(result.get("isError"), False)
        self.assertIn("b11", self.text(result))

    def test_unsupported_version_is_rejected_with_the_supported_list(self):
        err = self.error("tools/list", {"_meta": modern_meta(version="1900-01-01")})
        self.assertEqual(err["code"], -32022)
        self.assertEqual(err["data"]["requested"], "1900-01-01")
        self.assertIn(MODERN, err["data"]["supported"])

    def test_missing_client_capabilities_is_invalid_params(self):
        err = self.error("tools/list", {"_meta": modern_meta(caps=False)})
        self.assertEqual(err["code"], -32602)

    def test_both_eras_work_in_one_process(self):
        modern = self.result("tools/list", {"_meta": modern_meta()})
        legacy = self.result("tools/list")
        self.assertIn("resultType", modern)
        self.assertNotIn("resultType", legacy)
        self.assertEqual(modern["tools"], legacy["tools"])


if __name__ == "__main__":
    unittest.main()
