"""Exercise the real copy/paste path, never mock an API response."""
import json
from unittest.mock import patch


def prepare(test):
    test.button('ChatGPT用の依頼文を作成').click().run()
    test.clean()
    return test.app.session_state['manual_active_request']


def paste(test, value):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    next(t for t in test.app.text_area if t.label == 'ChatGPTの回答を貼り付け').set_value(text).run()
    test.checkbox('今回の依頼文への回答であることを確認しました').check().run()
    with patch('miyabi.ai_client.generate', side_effect=AssertionError('An API must never be called')):
        test.button('回答を取り込む').click().run()
    test.clean()


def import_response(test, value):
    request = prepare(test)
    paste(test, value)
    return request
