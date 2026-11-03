import json
import os
import unittest
from unittest.mock import patch

from miyabi.ai_client import GenerationError, MODES, SYSTEM_PROMPT, generate, manual_prompt, parse_response, prepare_request
from ai_fixtures import RESULTS

BASE = dict(genre="暮らしを整える", audience="50代の女性", problem="始められない", message="小さな一歩から",
            purpose="共感", keyword="暮らし", theme="暮らしを整える", search_intent="小さく始める方法", title="暮らしの一歩",
            outline="## 小さな一歩", word_count=2000, revision="", mode=MODES[0], section="## 一歩",
            existing_body="元の本文", memo="・引き出しを整理した", experience="引き出しを片付けた",
            experience_problem="物が見つからない", experience_thought="小さく始めよう", experience_tried="一つだけ整理した",
            experience_message="無理なく", notes="秘密の備考", api_key="秘密のキー")


class ManualPromptTests(unittest.TestCase):
    def test_four_steps_accept_plain_and_fenced_json_without_network(self):
        for kind, result in RESULTS.items():
            request = prepare_request(kind, BASE, 'chatgpt-manual')
            raw = json.dumps(result, ensure_ascii=False)
            for text in (raw, '```json\n' + raw + '\n```'):
                with self.subTest(kind=kind), patch('socket.create_connection', side_effect=AssertionError('network forbidden')):
                    self.assertEqual(parse_response(request, text), result)
            prompt = manual_prompt(request)
            self.assertIn('JSON', prompt)
            self.assertNotIn('秘密の', prompt)
            self.assertIn('事実を付け足しません', prompt)

    def test_plain_markdown_long_form_is_accepted_without_claiming_checks_passed(self):
        for kind, key in (('body', 'body'), ('style', 'converted'), ('outline', 'outline')):
            values = BASE | {'body': '元の文章', 'style_mode': 'やさしく温かい'}
            request = prepare_request(kind, values, 'chatgpt-manual')
            result = parse_response(request, '## ゆっくり始める\n\n私の文章です。')
            self.assertIn('私の文章', result[key])
            if kind == 'outline': self.assertTrue(all(c['assessment'].startswith('未確認') for c in result['checks']))

    def test_broken_structured_answers_do_not_become_article_text(self):
        for kind in ('themes', 'titles', 'body', 'outline'):
            request = prepare_request(kind, BASE, 'chatgpt-manual')
            for value in ('', '{invalid JSON', '{"other":"wrong"}'):
                with self.subTest(kind=kind, value=value), self.assertRaises(GenerationError): parse_response(request, value)
        with self.assertRaises(GenerationError): parse_response(prepare_request('themes', BASE, 'chatgpt-manual'), 'あ' * 100001)

    def test_six_modes_only_include_needed_material(self):
        for mode in MODES:
            material = json.loads(prepare_request('body', BASE | {'mode': mode}, 'chatgpt-manual').input_json)['material']
            self.assertEqual(material['experience'], '引き出しを片付けた')
            self.assertEqual('existing_body' in material, mode == MODES[4])
            self.assertEqual('memo' in material, mode == MODES[5])
            self.assertEqual('section' in material, mode == MODES[2])

    def test_missing_requirements_and_changed_material_fingerprint(self):
        for kind, change in [('themes', {'problem': ''}), ('titles', {'theme': ''}), ('body', {'title': ''}),
                             ('body', {'word_count': 9000}), ('body', {'mode': MODES[2], 'section': ''}),
                             ('outline', {'revision': 'H2だけ修正', 'outline': ''})]:
            with self.subTest(kind=kind), self.assertRaises(GenerationError): prepare_request(kind, BASE | change, 'chatgpt-manual')
        first = prepare_request('themes', BASE, 'chatgpt-manual')
        self.assertNotEqual(first.fingerprint, prepare_request('themes', BASE | {'problem': '別の悩み'}, 'chatgpt-manual').fingerprint)

    def test_legacy_key_and_enabled_flag_cannot_enable_api(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': 'old-key-not-to-be-used'}), patch('socket.create_connection', side_effect=AssertionError('network forbidden')):
            with self.assertRaisesRegex(GenerationError, 'APIを利用しません'):
                generate(prepare_request('themes', BASE, 'chatgpt-manual'))


if __name__ == '__main__': unittest.main()
