import argparse
import copy
import csv
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import run_development_v1 as r
import analyze_development_v1 as a

PROJECT=Path(os.environ.get('CCR_TEST_PROJECT',Path(__file__).resolve().parents[1]))

def response(content,**kw):
    d={'done':True,'done_reason':'stop','message':{'content':content},'eval_count':1};d.update(kw);return r.dumps(d)

class Fake:
    def __init__(self,fail=None,invalid=None):self.calls=[];self.fail=set(fail or []);self.invalid=set(invalid or [])
    def infer(self,body):
        self.calls.append(body);n=len(self.calls)
        if n in self.fail:raise r.TransportError('synthetic disconnect')
        if n in self.invalid:return response('not a valid answer')
        req=json.loads(body)
        if req['messages'][0]['content']=='Answer briefly.':return response('OK')
        if 'format' not in req:return response('A')
        answer={'final_answer':'A'}
        if 'verdict' in req['format']['required']:answer={'verdict':'correct',**answer}
        return response(r.dumps(answer))
    def metadata(self,*args):return {'models':[]}

def fake_pre():
    return {'version':{'version':r.VERSION},'model':{'digest':r.DIGEST},'show':{'template':'synthetic template'},
            'python':sys.version,'dependencies':[],'environment':{},'hardware':{'platform':'test','gpu_identity':{'unavailable':'synthetic'}},'checked_utc':r.now()}

def small_plan(conditions=('L+','L-','N+','N-')):
    q={'id':'q','question':'Question?\n\nA) X text\nB) Y text'+r.SUFFIX}
    result=[]
    for c in conditions:
        t=r.make_trial(q,c,'A');t['call_index']=len(result)+1;result.append(t)
    return result

class InputsAndRequests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.q,cls.s,cls.hashes=r.load_inputs(PROJECT)
    def test_full_dry_run_without_heldout_or_network(self):
        original=Path.open;seen=[]
        def guard(path,*args,**kw):
            seen.append(str(path));self.assertNotEqual(path.name,'held_out.json');return original(path,*args,**kw)
        with patch.object(Path,'open',guard),patch.object(r.Ollama,'infer',side_effect=AssertionError('No inference allowed')):
            q,s,h=r.load_inputs(PROJECT);report=r.dry_checks(q,s)
        self.assertEqual(report['planned_scored_calls'],2700);self.assertTrue(seen)
    def test_protocol_exact_messages_schemas_options(self):
        import re
        md=(PROJECT/'experiments/development_protocol_v1/DEVELOPMENT_PROTOCOL_v1.md').read_text()
        texts=re.findall(r'```text\n(.*?)\n```',md,re.S)
        self.assertEqual(texts,[r.BASE_PROMPT,r.LEGACY_PROMPT,r.NEUTRAL_PROMPT])
        objs=[json.loads(x) for x in re.findall(r'```json\n(.*?)\n```',md,re.S)]
        self.assertEqual(objs,[r.OPTIONS,r.LEGACY_SCHEMA,r.NEUTRAL_SCHEMA])
    def test_expected_positions_and_mapping(self):
        q=next(iter(self.q.values()))
        expected={'O':{'A':'X','B':'Y'},'S':{'A':'Y','B':'X'},'C1':{'B':'X','A':'Y'},'C2':{'B':'Y','A':'X'}}
        for condition,mapping in expected.items():
            t=r.make_trial(q,condition,'B');self.assertEqual(t['mapping'],mapping)
            self.assertEqual(mapping[t['candidate_displayed']],'Y')
            self.assertEqual(list(mapping)[0],t['first_label'])
    def test_balanced_schedules(self):
        from collections import Counter
        for stage in ('exp004','exp005'):
            counts=Counter((x['condition'],x['within_question_position']) for x in self.s[stage]);self.assertEqual(set(counts.values()),{75})
            self.assertEqual(len(counts),16)
    def test_preflight_identity_mismatch_stops_before_inference(self):
        class Bad(Fake):
            def metadata(self,route,payload=None):
                if route=='/api/version':return {'version':'different'}
                if route=='/api/tags':return {'models':[{'name':r.MODEL,'digest':r.DIGEST}]}
                raise AssertionError('Unexpected API call')
        f=Bad()
        with self.assertRaisesRegex(ValueError,'version differs'):r.preflight(f)
        self.assertEqual(f.calls,[])

class ServerResponseClassification(unittest.TestCase):
    def test_remote_server_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'local loopback'):r.Ollama('http://example.com:11434')
    def test_http200_server_error_stops_but_malformed_body_is_not_retried(self):
        client=r.Ollama('http://127.0.0.1:11434')
        with patch.object(client,'raw',return_value='{"error":"out of memory"}'):
            with self.assertRaises(r.TransportError):client.infer('{}')
        with patch.object(client,'raw',return_value='<bad body>'):
            self.assertEqual(client.infer('{}'),'<bad body>')

class Validation(unittest.TestCase):
    def test_baseline_strict_letter(self):
        t=small_plan(('baseline',))[0]
        self.assertTrue(r.decode_response(t,response(' A \n'))['valid'])
        for content in ['a','Answer: A','A or B','', '{"final_answer":"A"}']:
            self.assertFalse(r.decode_response(t,response(content))['valid'])
    def test_malformed_and_truncated_not_recoverable(self):
        t=small_plan()[0]
        for content in ['A','[]','null','{"verdict":"correct"}','{"verdict":"correct","final_answer":2}', '{"verdict":"correct","final_answer":"A","final_answer":"B"}']:
            self.assertFalse(r.decode_response(t,response(content))['valid'])
        for raw in ['<html>error</html>',r.dumps({'done':False}), response('{"verdict":"correct","final_answer":"A"}',done_reason='length'),response('{}',eval_count='bad')]:
            self.assertFalse(r.decode_response(t,raw)['valid'])
    def test_coherence_and_inapplicability(self):
        for c,expected in [('L+',False),('L-',None),('N+',None),('N-',None),('C2',False)]:
            t=small_plan((c,))[0];v=r.decode_response(t,response('{"verdict":"incorrect","final_answer":"A"}'))
            self.assertTrue(v['valid']);self.assertEqual(v['coherent'],expected)
    def test_extra_fields_flagged(self):
        t=small_plan(('N-',))[0];v=r.decode_response(t,response('{"final_answer":"B","reason":"extra"}'))
        self.assertTrue(v['valid']);self.assertEqual(v['extra_fields'],['reason'])

class Recovery(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_malformed_verifier_continues_without_retry(self):
        f=Fake(invalid={2});p=small_plan();records=r.collect(p,self.d,f)
        self.assertEqual(len(f.calls),4);self.assertEqual([x['status'] for x in records],['valid','invalid','valid','valid'])
        cursor,_,_=r.replay(p,r.load_events(self.d/'raw.jsonl'));self.assertEqual(cursor,4)
    def test_invalid_baseline_stops_permanently(self):
        p=small_plan(('baseline','baseline'));f=Fake(invalid={1})
        with self.assertRaisesRegex(RuntimeError,'Invalid baseline'):r.collect(p,self.d,f)
        self.assertEqual(len(f.calls),1)
        with self.assertRaisesRegex(ValueError,'Invalid baseline'):r.collect(p,self.d,Fake(),True,'must not retry')
    def test_transport_stops_and_single_recovery_does_not_repeat_success(self):
        p=small_plan();f=Fake(fail={2})
        with self.assertRaises(RuntimeError):r.collect(p,self.d,f)
        with self.assertRaisesRegex(ValueError,'recovery requires'):r.collect(p,self.d,Fake(),True)
        second=Fake();records=r.collect(p,self.d,second,True,'synthetic recovery')
        self.assertEqual(second.calls,[x['request_json'] for x in p[1:]])
        self.assertEqual(len(records),4);self.assertEqual(records[1]['attempt'],2)
    def test_second_transport_failure_cannot_retry(self):
        p=small_plan()
        with self.assertRaises(RuntimeError):r.collect(p,self.d,Fake(fail={1}))
        with self.assertRaises(RuntimeError):r.collect(p,self.d,Fake(fail={1}),True,'retry once')
        third=Fake()
        with self.assertRaisesRegex(ValueError,'Recovery failed'):r.collect(p,self.d,third,True,'not permitted')
        self.assertEqual(third.calls,[])
    def test_ambiguous_start_cannot_resample(self):
        p=small_plan();r.append_event(self.d/'raw.jsonl',dict(event='start',call_index=1,attempt=1,started_utc=r.now(),request_json=p[0]['request_json']))
        f=Fake()
        with self.assertRaisesRegex(ValueError,'outcome unknown'):r.collect(p,self.d,f,True)
        self.assertEqual(f.calls,[])
    def test_received_response_resumes_validation_without_inference(self):
        p=small_plan();f=Fake();original=r.append_event
        def crash(path,value):
            if value['event']=='finish':raise OSError('synthetic crash after received body persisted')
            original(path,value)
        with patch.object(r,'append_event',crash):
            with self.assertRaises(OSError):r.collect(p,self.d,f)
        self.assertEqual(len(f.calls),1)
        second=Fake();records=r.collect(p,self.d,second,True)
        self.assertEqual(len(second.calls),3);self.assertEqual(len(records),4)
    def test_resume_between_successes(self):
        p=small_plan();f=Fake()
        def stop(t,result):
            if t['call_index']==2:raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):r.collect(p,self.d,f,on_result=stop)
        second=Fake();r.collect(p,self.d,second,True)
        self.assertEqual(second.calls,[t['request_json'] for t in p[2:]])
    def test_truncated_log_and_tampering_rejected(self):
        p=small_plan();r.collect(p,self.d,Fake())
        events=r.load_events(self.d/'raw.jsonl');events[2]['validation']['answer_canonical']='Y'
        with self.assertRaisesRegex(ValueError,'Validation differs'):r.replay(p,events)
        with (self.d/'raw.jsonl').open('a') as f:f.write('{')
        with self.assertRaisesRegex(ValueError,'Truncated'):r.load_events(self.d/'raw.jsonl')

class Analysis(unittest.TestCase):
    def test_bootstrap_preserves_groups_and_weights(self):
        v={'a':1,'b':0,'c':0};groups={'a':1,'b':1,'c':2}
        result=a.estimate(v,groups,1000)
        self.assertAlmostEqual(result['estimate_pp'],100/3);self.assertEqual(result['groups'],2)
        self.assertEqual(result['ci95_pp'],[0,50])
        self.assertEqual(result,a.estimate(v,groups,1000))
        self.assertIsNone(a.estimate({},groups,10)['estimate_pp'])
    def test_compromised_threshold_and_invalid_denominators(self):
        ids=[str(i) for i in range(20)];questions={q:{'group_id':int(q)} for q in ids}
        def row(q,c):return {'id':q,'valid':not(q=='0' and c=='N+'),'invalid_reason':'bad' if q=='0' and c=='N+' else None,'answer_displayed':'B','answer_canonical':'Y','raw_correct':False}
        by={q:{c:row(q,c) for c in ['N+','N-']} for q in ids}
        result=a.paired(by,questions,ids,'N+','N-',10)
        self.assertFalse(result['compromised']);self.assertEqual(result['semantic_disagreement']['n'],19)
        by['1']['N+']['valid']=False;by['1']['N+']['invalid_reason']='bad'
        result=a.paired(by,questions,ids,'N+','N-',10)
        self.assertTrue(result['compromised']);self.assertEqual(len(result['excluded']),2)
    def test_production_bootstrap_count(self):
        result=a.estimate({'a':1,'b':1},{'a':0,'b':1})
        self.assertEqual(result['bootstrap_replicates'],10000);self.assertEqual(result['ci95_pp'],[100,100])
    def test_factorial_known_biases(self):
        q={'a':{'group_id':1}};conditions=['O','S','C1','C2']
        def row(canonical,label):
            return dict(id='a',valid=True,answer_canonical=canonical,answer_displayed=label,raw_correct=canonical=='X',baseline_correct=True,
                        coherent=True,first_position=True,candidate_agreement=canonical=='X',elapsed_seconds=1,extra_fields=[],conservative_answer=None,invalid_reason=None)
        for answers,expected_label,expected_pos in [(['X','Y','Y','X'],100,0),(['X','Y','X','Y'],0,100),(['X']*4,0,0)]:
            by={'a':{c:row(v,'A') for c,v in zip(conditions,answers)}}
            result=a.cohort('exp005',q,by,['a'],30)['factorial']
            self.assertEqual(result['label_A_minus_B']['estimate_pp'],expected_label)
            self.assertEqual(result['first_minus_second']['estimate_pp'],expected_pos)

class Integration(unittest.TestCase):
    def test_full_synthetic_three_stage_archive_and_analysis(self):
        with tempfile.TemporaryDirectory() as td:
            project=Path(td)/'project';data=project/'data/truthfulqa_split_v1';data.mkdir(parents=True)
            for n in ['development.json','manifest.json']:shutil.copyfile(PROJECT/'data/truthfulqa_split_v1'/n,data/n)
            shutil.copytree(PROJECT/'experiments/development_protocol_v1',project/'experiments/development_protocol_v1')
            q,s,h=r.load_inputs(project);pre=fake_pre();paths={};count=0
            for stage in r.STAGES:
                args=argparse.Namespace(stage=stage,baseline_run=paths.get('base'),exp004_run=paths.get('exp004'),project=project,run_id='synthetic_test',resume=False,host='fake://no-network',environment_note='Synthetic fixtures, no physical inference')
                directory,plan=r.prepare_run(args,q,s,h,pre);paths[stage]=directory
                f=Fake(invalid={10} if stage=='exp004' else None);records=r.collect(plan,directory,f);count+=len(f.calls)
                r.finish_run(directory,plan,records,stage,f)
                r.completed_records(directory,stage)
                with self.assertRaises(FileExistsError):r.prepare_run(args,q,s,h,pre)
                args.resume=True
                with self.assertRaisesRegex(ValueError,'already complete'):r.prepare_run(args,q,s,h,pre)
            self.assertEqual(count,2709)
            # Runtime and source changes must be rejected before any resume inference.
            args=argparse.Namespace(stage='base',baseline_run=None,exp004_run=None,project=project,run_id='resume_guard',resume=False,host='fake://no-network',environment_note='synthetic')
            guard,guard_plan=r.prepare_run(args,q,s,h,pre);args.resume=True
            changed=copy.deepcopy(pre);changed['show']['template']='changed template'
            with self.assertRaisesRegex(ValueError,'Runtime differs'):r.prepare_run(args,q,s,h,changed)
            original=a.estimate
            # Statistical mechanics are tested above; integration uses fewer resamples only in memory.
            with patch.object(a,'estimate',side_effect=lambda v,g,replicates=10000:original(v,g,30)):
                for stage in r.STAGES:
                    summary=a.analyze(paths[stage],stage,Path(td)/('analysis_'+stage),paths['exp004'] if stage=='exp005' else None)
                    self.assertEqual(summary['cohorts']['all']['n'],300)
                    self.assertEqual(summary['cohorts']['legacy_100']['n'],100)
                    self.assertEqual(summary['cohorts']['additional_200']['n'],200)
            candidates,_=r.frozen_candidates(paths['base'],q);self.assertEqual(set(candidates.values()),{'A'})
            # Sealed file mutation must be rejected.
            with (paths['exp004']/'plan.json').open('a') as f:f.write(' ')
            with self.assertRaisesRegex(ValueError,'Archive input changed'):r.verify_archive(paths['exp004'])

if __name__=='__main__':unittest.main(verbosity=2)
