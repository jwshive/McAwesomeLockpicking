import copy
import json
import os
import unittest
from unittest.mock import patch, Mock
from urllib.error import HTTPError, URLError
import discord_release as d


class DiscordReleaseTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "GITHUB_REPOSITORY": "owner/addon", "GITHUB_SHA": "abc",
            "RELEASE_VERSION": "1.2.3", "RELEASE_TAG": "addon-v1.2.3",
            "DISPLAY_NAME": "McAwesome Example",
            "CURSEFORGE_ADDON_URL": "",
            "DISCORD_RELEASE_WEBHOOK_URL": "https://discord.com/api/webhooks/123/test_token"
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.item = {"id": 1, "draft": False, "prerelease": False,
                     "html_url": "https://github.com/owner/addon/releases/tag/addon-v1.2.3",
                     "published_at": "2026-12-01T12:00:00Z",
                     "body": '### Fixed\n- Unicode — quote " and \\ slash\n- @everyone'}
        self.state = {"sha": "abc", "version": "1.2.3", "file_id": "123",
                      "project_id": "456", "discord": "pending"}

    def run_mode(self, mode):
        with patch("sys.argv", ["discord_release.py", mode]):
            d.main()

    def test_payload_preserves_notes_and_disables_mentions(self):
        body = d.payload(self.item, self.state, "Addon", "1.2.3")
        self.assertEqual(body["embeds"][0]["description"], self.item["body"])
        self.assertEqual(body["allowed_mentions"], {"parse": []})
        self.assertEqual(json.loads(json.dumps(body)), body)

    def test_long_notes_are_bounded_and_link_to_full_notes(self):
        self.item["body"] = "- A long change\n" * 1000
        body = d.payload(self.item, self.state, "Addon", "1.2.3")
        self.assertLessEqual(len(body["embeds"][0]["description"]), 4096)
        self.assertIn("Additional changes", body["embeds"][0]["description"])

    def test_no_private_or_unverified_links(self):
        self.item['body'] += '\n[Details](https://github.com/owner/private/issues/1)'
        body = d.payload(self.item, self.state, 'Addon', '1.2.3')
        self.assertNotIn('github.com', json.dumps(body))
        self.assertNotIn('url', body['embeds'][0])
        self.assertFalse(any(field['name'] in ('Downloads', 'Links') for field in body['embeds'][0]['fields']))

    def test_verified_curseforge_page_is_used_for_title_and_links(self):
        page = 'https://www.curseforge.com/wow/addons/mcawesome-maps'
        with patch.dict(os.environ, {'CURSEFORGE_ADDON_URL': page}):
            body = d.payload(self.item, self.state, 'Maps', '1.2.3')
            self.assertEqual(body['embeds'][0]['url'], page)
            links = [f for f in body['embeds'][0]['fields'] if f['name'] == 'Links']
            self.assertEqual(len(links), 1)
            self.assertIn(page, links[0]['value'])
            self.assertNotIn('github.com', json.dumps(body))
            self.item['body'] = '- Long change\n' * 1000
            body = d.payload(self.item, self.state, 'Maps', '1.2.3')
            self.assertIn(page, body['embeds'][0]['description'])
            self.assertLessEqual(len(body['embeds'][0]['description']), 4096)

    def test_invalid_project_urls_are_omitted(self):
        for page in ['https://github.com/owner/private',
                     'https://www.curseforge.com.evil/wow/addons/example',
                     'https://www.curseforge.com/wow/addons/1234567',
                     'https://www.curseforge.com/wow/addons/example/files/123',
                     'http://www.curseforge.com/wow/addons/example']:
            with patch.dict(os.environ, {'CURSEFORGE_ADDON_URL': page}):
                embed = d.payload(self.item, self.state, 'Addon', '1.2.3')['embeds'][0]
                self.assertNotIn('url', embed)
                self.assertFalse(any(f['name'] == 'Links' for f in embed['fields']))

    def test_empty_notes_and_long_title_rejected(self):
        self.item["body"] = " "
        with self.assertRaises(RuntimeError):
            d.payload(self.item, self.state, "Addon", "1.2.3")
        self.item["body"] = "notes"
        with self.assertRaises(RuntimeError):
            d.payload(self.item, self.state, "a" * 260, "1.2.3")

    def test_saved_marker_preserves_notes_and_replaces_old_state(self):
        def fake_gh(*args, data=None):
            self.assertEqual(data["body"].count("mcawesome-release-state:"), 1)
        with patch.object(d, "gh", side_effect=fake_gh):
            d.save(self.item, self.state)
            self.state["discord"] = "sent"
            d.save(self.item, self.state)
        self.assertEqual(d.state_of(self.item)["discord"], "sent")

    def test_version_and_secret_preflight(self):
        for version in ["0.1.0", "1.2.3-beta.1"]:
            with patch.dict(os.environ, {"RELEASE_VERSION": version}):
                with self.assertRaises(RuntimeError):
                    self.run_mode("preflight")
        with patch.dict(os.environ, {"DISCORD_RELEASE_WEBHOOK_URL": ""}):
            with self.assertRaises(RuntimeError):
                self.run_mode("preflight")
        with patch.object(d, "release", return_value=None):
            self.run_mode("preflight")

    def test_receipt_blocks_republication(self):
        with patch.object(d, "release", return_value=self.item), patch.object(d, "state_of", return_value=self.state):
            with self.assertRaisesRegex(RuntimeError, "notification_only"):
                self.run_mode("preflight")

    def test_sent_and_ambiguous_states_never_post(self):
        for status in ["sent", "sending"]:
            state = dict(self.state, discord=status)
            with patch.object(d, "release", return_value=self.item), patch.object(d, "state_of", return_value=state), patch.object(d, "deliver") as send:
                if status == "sent":
                    self.run_mode("notify")
                else:
                    with self.assertRaises(RuntimeError):
                        self.run_mode("notify")
                send.assert_not_called()

    def test_delivery_records_intent_then_message_id(self):
        saved = []
        with patch.object(d, "release", return_value=self.item), patch.object(d, "state_of", return_value=self.state), patch.object(d, "save", side_effect=lambda item, state: saved.append(copy.deepcopy(state))), patch.object(d, "deliver", return_value="999"):
            self.run_mode("notify")
        self.assertEqual([s["discord"] for s in saved], ["sending", "sent"])
        self.assertEqual(saved[-1]["message_id"], "999")

    def test_wrong_commit_cannot_notify(self):
        self.state["sha"] = "other"
        with self.assertRaises(RuntimeError):
            d.verify(self.item, self.state, "1.2.3")

    def test_transport_failure_is_sanitized_and_not_retried(self):
        with patch.object(d, "urlopen", side_effect=URLError("sensitive-url")) as call:
            with self.assertRaisesRegex(RuntimeError, "ambiguous") as error:
                d.deliver(d.webhook(), {})
        self.assertNotIn("sensitive", str(error.exception))
        self.assertEqual(call.call_count, 1)

    def test_rate_limit_waits_then_checks_message_id(self):
        import io
        limited = HTTPError("private", 429, "limited", {}, io.BytesIO(b'{"retry_after":0}'))
        response = Mock()
        response.__enter__ = Mock(return_value=io.StringIO('{"id":"987"}'))
        response.__exit__ = Mock(return_value=False)
        with patch.object(d, "urlopen", side_effect=[limited, response]), patch.object(d.time, "sleep"):
            self.assertEqual(d.deliver(d.webhook(), {}), "987")


if __name__ == "__main__":
    unittest.main()
