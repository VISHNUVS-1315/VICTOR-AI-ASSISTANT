import tempfile
import unittest
from pathlib import Path
from victor_core import validate, execute, demo_plan, workspace_path

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
    def tearDown(self):
        self.tmp.cleanup()
    def test_demo(self):
        self.assertTrue(execute(demo_plan(),self.root,lambda _:None))
        self.assertIn("Victor demo",(self.root/"victor-demo"/"README.md").read_text())
    def test_no_overwrite(self):
        execute(demo_plan(),self.root,lambda _:None)
        with self.assertRaises(FileExistsError):
            execute(demo_plan(),self.root,lambda _:None)
    def test_escape(self):
        for path in ("../outside","C:/Windows","/etc/passwd","a/../b","a\\b","NUL.txt"):
            with self.subTest(path=path),self.assertRaises(ValueError):
                workspace_path(self.root,path)
    def test_unknown_action(self):
        with self.assertRaises(ValueError):
            validate({"summary":"bad","steps":[{"action":"shell","command":"echo hi"}]},self.root)
    def test_stop(self):
        self.assertFalse(execute(demo_plan(),self.root,lambda _:None,lambda:True))
        self.assertFalse((self.root/"victor-demo").exists())
    def test_app_allowlist(self):
        with self.assertRaises(ValueError):
            validate({"summary":"bad","steps":[{"action":"open_app","app":"powershell"}]},self.root)

if __name__=="__main__":
    unittest.main()
