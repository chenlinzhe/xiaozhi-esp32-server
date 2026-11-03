"""Exercise actual provider methods without loading optional application deps."""
import ast
import asyncio
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace as S
from typing import List, Tuple, Optional

ROOT = Path(__file__).parents[1] / 'main/xiaozhi-server/core/providers'

def method(path, name, ns):
    tree = ast.parse((ROOT / path).read_text(encoding='utf-8'))
    node = next(n for c in tree.body if isinstance(c, ast.ClassDef) for n in c.body if getattr(n, 'name', '') == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), ns)
    return ns[name]

LOGGER = S(bind=lambda **kw: S(info=lambda *a: None, debug=lambda *a: None, error=lambda *a: None))

class ProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_asr_timeout_defaults_and_validation(self):
        import os
        fn = method(Path('asr/openai.py'), '__init__', dict(os=os, InterfaceType=S(NON_STREAM='nonstream')))
        with tempfile.TemporaryDirectory() as directory:
            obj = S()
            fn(obj, {'output_dir': directory}, False)
            self.assertEqual((obj.connect_timeout, obj.read_timeout), (5, 20))
            for field in ['connect_timeout', 'read_timeout']:
                with self.assertRaises(ValueError):
                    fn(S(), {'output_dir': directory, field: 0}, False)

    async def test_asr_request_runs_off_event_loop_with_timeout(self):
        main_thread = threading.get_ident()
        captured = {}
        def post(*args, **kwargs):
            captured.update(kwargs)
            self.assertNotEqual(main_thread, threading.get_ident())
            return S(status_code=200, text='ok', json=lambda: {'text': 'hello'})
        fn = method(Path('asr/openai.py'), 'speech_to_text', dict(asyncio=asyncio, time=time, List=List, Tuple=Tuple, Optional=Optional, requests=S(post=post), logger=LOGGER, TAG='test'))
        obj = S(api_key='test', api_url='unused', model='test', connect_timeout=2, read_timeout=8)
        with tempfile.TemporaryDirectory() as directory:
            audio = Path(directory) / 'audio.wav'
            audio.write_bytes(b'test audio')
            result = await fn(obj, [], 'test', artifacts=S(file_path=str(audio)))
        self.assertEqual(result[0], 'hello')
        self.assertEqual(captured['timeout'], (2, 8))

if __name__ == '__main__':
    unittest.main()
