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
    async def test_vl_language_can_follow_question_or_be_configured(self):
        captured = {}
        def create(**kw):
            captured.update(kw)
            return S(choices=[S(message=S(content='ok'))])
        fn = method(Path('vllm/openai.py'), 'response', dict(logger=LOGGER, TAG='test'))
        obj = S(model_name='test', client=S(chat=S(completions=S(create=create))))
        for language in ['English', 'Chinese', 'auto', '']:
            obj.response_language = language
            self.assertEqual(fn(obj, 'Describe this.', 'image'), 'ok')
            question = captured['messages'][0]['content'][0]['text']
            if language and language != 'auto':
                self.assertIn('respond in ' + language, question)
            else:
                self.assertEqual(question, 'Describe this.')

if __name__ == '__main__':
    unittest.main()
