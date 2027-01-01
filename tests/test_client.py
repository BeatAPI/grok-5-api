import json
import os
import unittest
from unittest.mock import patch
import beatapi_grok_5 as g
from beatapi_grok_5.compare import compare


@patch.dict(os.environ, {"BEATAPI_API_KEY":"test-only"}, clear=True)
class Client(unittest.TestCase):
    def test_chart(self):
        d = compare()
        self.assertEqual(d["source"],"https://x.com/SpaceXSI/status/2138737888007487986")
        self.assertEqual(d["date_utc"],"2026-12-31")
        self.assertEqual([row[-1] for row in d["rows"]],[18.9,42.4,194,None])
        self.assertIsNone(d["rows"][-1][2])
        self.assertEqual(d["rows"][2][1],"Elo")

    def test_cache_tiers(self):
        for model, rate in zip(g.MODELS, [105,175,175]):
            for n, factor in [(199999,1),(200000,2),(200001,2)]:
                for cached in [0,157,n]:
                    for output in [0,333]:
                        expected = ((n-cached)*700+cached*rate+output*2100)*factor/1e9
                        cost = g.estimate(model,n,output,cached)
                        self.assertEqual(cost["tier"],"standard" if factor==1 else "200k_plus")
                        self.assertTrue(cost["estimate_only"])
                        for key in ["budget_usd","minimum_usd","maximum_usd"]:
                            self.assertEqual(cost[key],expected)

    def test_price(self):
        for m in g.MODELS:
            self.assertEqual(g.estimate(m,1000,0,1000)["minimum_usd"],0.000105 if m==g.MODELS[0] else 0.000175)
            self.assertEqual(g.estimate(m,199999,0)["maximum_usd"],0.1399993)
            self.assertEqual(g.estimate(m,200000,0),dict(minimum_usd=0.28,maximum_usd=0.28,budget_usd=0.28,tier="200k_plus",estimate_only=True))
            self.assertEqual(g.estimate(m,200001,10)["minimum_usd"],0.2800434)
        for args in [(1,0,2),(-1,1),(True,0),(1,0.2)]:
            with self.assertRaises(ValueError):
                g.estimate(m,*args)

    @patch("http.client.HTTPSConnection")
    def test_reject(self,https):
        for bad in ["grok-5","grok-5-beta","grok-4.7 ",""]:
            with self.assertRaises(ValueError): g.chat(bad,"hello",confirm_paid=True)
            with self.assertRaises(ValueError): g.estimate(bad,1,1)
        for opts in [{},{"confirm_paid":1},{"confirm_paid":True,"max_tokens":0}]:
            with self.assertRaises(ValueError): g.chat(g.MODELS[0],"hello",**opts)
        os.environ.clear()
        with self.assertRaises(ValueError): g.chat(g.MODELS[0],"hello",confirm_paid=True)
        https.assert_not_called()

    @patch("http.client.HTTPSConnection")
    def test_contract(self,https):
        resp = https.return_value.getresponse.return_value
        resp.status = 200
        item = dict(choices=[dict(message={"content":"ok"},finish_reason="stop")])
        resp.read.return_value=json.dumps(item)
        for model in g.MODELS:
            result = g.chat(model,"hello",confirm_paid=True)
            self.assertEqual(result["text"],"ok")
            self.assertIsNone(result["estimate"])
            https.assert_called_with("direct.beatapi.io",timeout=150)
            method,path,body,headers = https.return_value.request.call_args.args
            self.assertEqual((method,path),("POST","/v1/chat/completions"))
            self.assertEqual(headers["Authorization"],"Bearer test-only")
            self.assertEqual(json.loads(body),dict(model=model,max_tokens=2000,stream=False,messages=[dict(role="user",content="hello")]))
        item["usage"]=dict(prompt_tokens=1000,completion_tokens=200,prompt_tokens_details={"cached_tokens":400},completion_tokens_details={"reasoning_tokens":50})
        resp.read.return_value=json.dumps(item)
        self.assertEqual(g.chat(model,"hello",confirm_paid=True)["estimate"]["minimum_usd"],0.00091)

    @patch("http.client.HTTPSConnection")
    def test_errors(self,https):
        resp = https.return_value.getresponse.return_value
        for status in [301,401,402,429,500]:
            resp.status = status
            with self.assertRaisesRegex(RuntimeError,str(status)): g.chat(g.MODELS[0],"test",confirm_paid=True)
        resp.status=200
        for raw in ["no","{}",'{"choices":[{"finish_reason":"length"}]}','{"error":"test-only"}']:
            resp.read.return_value=raw
            with self.assertRaises(RuntimeError) as err: g.chat(g.MODELS[0],"test",confirm_paid=True)
            self.assertNotIn("test-only",str(err.exception))
        https.return_value.request.side_effect=TimeoutError("test-only")
        with self.assertRaisesRegex(RuntimeError,"Transport"):g.chat(g.MODELS[0],"test",confirm_paid=True)
