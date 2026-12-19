import json,tempfile,unittest,threading,urllib.request,urllib.error
from pathlib import Path
from unittest.mock import patch
import agent

class TestAgent(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name).resolve();self.work=root/'workspace';self.work.mkdir();self.work=self.work.resolve()
        p=patch.multiple(agent,WORK=self.work,DATA=root/'data',PENDING={},HISTORY=[]);p.start();self.addCleanup(p.stop)
    def test_path_boundaries(self):
        for path in ('../secret','C:/secret','/secret','a/../../b','a\\..\\b','CON.txt','foo:bar','foo.','a/..'):
            with self.subTest(path=path),self.assertRaises(ValueError):agent.path_for(path)
    def test_plan_needs_approval(self):
        obj={'reply':'Plan','steps':[{'action':'mkdir','path':'demo'},{'action':'write_file','path':'demo/a.txt','content':'hello'}]}
        with patch.object(agent,'ollama',return_value=agent.validate_plan(obj)):
            r=agent.plan('Make file')
        self.assertFalse((self.work/'demo').exists())
        res=agent.execute(r['plan_id']);self.assertTrue(res['ok']);self.assertEqual((self.work/'demo/a.txt').read_text(),'hello')
        with self.assertRaises(ValueError):agent.execute(r['plan_id'])
    def test_no_overwrite(self):
        p=self.work/'a.txt';p.write_text('original')
        with self.assertRaises(FileExistsError):agent.run_step({'action':'write_file','path':'a.txt','content':'new'})
        self.assertEqual(p.read_text(),'original')
    def test_unapproved_and_invalid_actions(self):
        with self.assertRaises(ValueError):agent.execute('not-approved')
        for step in ({'action':'shell','command':'dir'},{'action':'open_app','app':'powershell'},{'action':'read_file','path':'../secret'}):
            with self.assertRaises(ValueError):agent.validate_plan({'reply':'x','steps':[step]})
    def test_chat_history(self):
        with patch.object(agent,'ollama',return_value={'reply':'hello','steps':[]}):r=agent.plan('Hi')
        self.assertIsNone(r['plan_id']);self.assertEqual(agent.HISTORY[0]['reply'],'hello');self.assertTrue((agent.DATA/'history.json').is_file())
    def test_stop_on_failure(self):
        obj={'reply':'plan','steps':[{'action':'read_file','path':'missing'},{'action':'mkdir','path':'never'}]}
        with patch.object(agent,'ollama',return_value=agent.validate_plan(obj)):r=agent.plan('test')
        self.assertFalse(agent.execute(r['plan_id'])['ok']);self.assertFalse((self.work/'never').exists())
    def test_http_integration(self):
        server=agent.ThreadingHTTPServer(('127.0.0.1',0),agent.Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        with patch.object(agent,'PORT',server.server_port),patch.object(agent,'ollama',return_value={'reply':'Plan','steps':[{'action':'mkdir','path':'httpdemo'}]}):
            url=f'http://127.0.0.1:{server.server_port}'
            def post(path,body,authorized=True):
                headers={'Content-Type':'application/json'}
                if authorized:headers['X-Victor-Token']=agent.TOKEN
                return json.load(urllib.request.urlopen(urllib.request.Request(url+path,data=json.dumps(body).encode(),headers=headers),timeout=5))
            with self.assertRaises(urllib.error.HTTPError) as e:post('/api/plan',{'task':'Make a folder'},False)
            self.assertEqual(e.exception.code,403)
            self.assertIn(agent.TOKEN,urllib.request.urlopen(url,timeout=5).read().decode())
            plan=post('/api/plan',{'task':'Make folder'});self.assertFalse((self.work/'httpdemo').exists());self.assertTrue(post('/api/approve',{'plan_id':plan['plan_id']})['ok']);self.assertTrue((self.work/'httpdemo').is_dir())

    def test_auto_report(self):
        obj={'reply':'Plan','steps':[{'action':'mkdir','path':'auto'},{'action':'write_file','path':'auto/test.txt','content':'ok'}]}
        with patch.object(agent,'ollama',return_value=agent.validate_plan(obj)):r=agent.plan('Create test',auto=True)
        self.assertTrue(r['ok']);self.assertEqual(r['mode'],'Auto');self.assertEqual((self.work/'auto/test.txt').read_text(),'ok')
        self.assertEqual(agent.list_reports()[0]['id'],r['id'])
    def test_auto_does_not_launch_apps(self):
        obj={'reply':'Plan','steps':[{'action':'open_app','app':'notepad'}]}
        with patch.object(agent,'ollama',return_value=agent.validate_plan(obj)):r=agent.plan('Open notepad',auto=True)
        self.assertTrue(r['plan_id'])
    def test_schedule_fixed_readonly(self):
        row=agent.add_schedule('file_summary',5,'.')
        with self.assertRaises(ValueError):agent.add_schedule('open_app',5)
        agent.tick_schedules(row['next_run']+1)
        reports=agent.list_reports();self.assertEqual(reports[0]['mode'],'Scheduled');self.assertTrue(reports[0]['ok'])
        self.assertTrue(agent.remove_schedule(row['id']))
    def test_check_python_does_not_execute(self):
        f=self.work/'code.py';f.write_text("raise RuntimeError('not run')")
        self.assertIn('syntax check passed',agent.run_step({'action':'check_python','path':'code.py'}))

    def test_desktop_requires_approval(self):
        obj=agent.validate_plan({'reply':'Inspect','steps':[{'action':'desktop_inspect'}]})
        with patch.object(agent,'ollama',return_value=obj):r=agent.plan('Inspect window',auto=True)
        self.assertTrue(r['plan_id'])
        for raw in ({'action':'desktop_click','window':'','x':12,'y':10},{'action':'desktop_key','window':'Notepad','key':'win+r'},{'action':'desktop_type','window':'Notepad','text':'line\ncommand'}):
            with self.assertRaises(ValueError):agent.validate_plan({'reply':'Plan','steps':[raw]})
    def test_repair_new_copy(self):
        src=self.work/'broken.py';src.write_text('def broken(\n',encoding='utf-8')
        step=agent.validate_plan({'reply':'repair','steps':[{'action':'repair_python','path':'broken.py','output_path':'fixed.py','request':'Fix syntax'}]})['steps'][0]
        with patch.object(agent,'local_completion',side_effect=['def broken(', 'def broken():\n    return 1']):out=agent.run_step(step)
        self.assertIn('2 attempt(s)',out);self.assertTrue((self.work/'fixed.py').exists());self.assertEqual(src.read_text(encoding='utf-8'),'def broken(\n')
    def test_tests_require_separate_approval_and_hash(self):
        f=self.work/'test_sample.py';f.write_text('import unittest\n',encoding='utf-8')
        raw={'action':'run_tests','path':'test_sample.py'}
        with self.assertRaises(ValueError):agent.validate_plan({'reply':'x','steps':[raw,{'action':'mkdir','path':'another'}]})
        obj=agent.validate_plan({'reply':'test','steps':[raw]})
        with patch.object(agent,'ollama',return_value=obj):r=agent.plan('Run trusted test',auto=True)
        self.assertTrue(r['plan_id'])
        f.write_text('changed',encoding='utf-8')
        with self.assertRaises(RuntimeError):agent.run_step(obj['steps'][0])
    def test_admin_requires_separate_approval(self):
        with self.assertRaises(ValueError):agent.validate_plan({'reply':'x','steps':[{'action':'admin_console'},{'action':'desktop_inspect'}]})
        obj=agent.validate_plan({'reply':'x','steps':[{'action':'admin_console'}]})
        with patch.object(agent,'ollama',return_value=obj):self.assertTrue(agent.plan('admin console',auto=True)['plan_id'])
    def test_screen_capture_is_not_auto(self):
        obj=agent.validate_plan({'reply':'screen','steps':[{'action':'screen_analyze','question':'What error is shown?'}]})
        with patch.object(agent,'ollama',return_value=obj):self.assertTrue(agent.plan('see screen',auto=True)['plan_id'])

    def test_native_ephemeral_server(self):
        with patch.object(agent,'PORT',agent.PORT):
            server=agent.make_server(0)
            try:self.assertEqual(agent.PORT,server.server_port);self.assertGreater(server.server_port,0)
            finally:server.server_close()
    def test_greeting_and_desktop_entrypoint_present(self):
        root=Path(agent.ROOT)
        ui=(root/'index.html').read_text(encoding='utf-8')
        self.assertIn("Hello, I'm Victor. How can I help you?",ui)
        self.assertIn('window.VictorUI.greet',ui)
        compile((root/'desktop_app.py').read_text(encoding='utf-8'),'desktop_app.py','exec')

    def test_activity_progress(self):
        ident='a'*32
        with patch.object(agent,'ACTIVITIES',{}):
            def work():
                agent.progress('Executing','Step one',1,2)
                return {'ok':True,'reply':'Done'}
            result=agent.tracked(ident,work)
            self.assertTrue(result['ok'])
            row=agent.activity_snapshot(ident)
            self.assertEqual(row['stage'],'Completed')
            self.assertEqual(row['done'],1)
            self.assertEqual(row['total'],2)
            self.assertTrue(row['finished'])
    def test_activity_cancel_before_auto_execution(self):
        ident='b'*32
        with patch.object(agent,'ACTIVITIES',{}):
            def model(task):
                agent.stop_activity(ident)
                return {'reply':'Plan','steps':[{'action':'mkdir','path':'cancelled'}]}
            with patch.object(agent,'ollama',side_effect=model):
                with self.assertRaises(RuntimeError):
                    agent.tracked(ident,lambda:agent.plan('Create folder',auto=True))
            self.assertEqual(agent.activity_snapshot(ident)['stage'],'Stopped')

if __name__=='__main__':unittest.main()
