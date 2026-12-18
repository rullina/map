"""Offline UI regression tests. Requires Python Playwright and Chromium (see docs/WORKFLOW.md)."""
import json
from copy import deepcopy
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SEED = json.loads((ROOT / "map/progress.json").read_text(encoding="utf-8"))


class ProgressImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(offline=True)
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.goto((ROOT / "index.html").as_uri() + "#Q02")
        self.page.get_by_role("button", name="Заметки", exact=True).click()
        self.page.locator("#note").fill("Локальная заметка")
        self.original = self.export()

    def download(self, selector):
        with self.page.expect_download() as downloaded:
            self.page.locator(selector).click()
        file = downloaded.value
        self.assertRegex(file.suggested_filename, r"^tavda-progress-[0-9]{4}-[0-9]{2}-[0-9]{2}\.json$")
        return json.loads(file.path().read_text(encoding="utf-8"))

    def export(self):
        p = self.page
        p.locator("#fileOpen").click()
        data = self.download("#export")
        p.locator("#close").click()
        return data

    def choose(self, data):
        p = self.page
        p.locator("#fileOpen").click()
        with p.expect_file_chooser() as picker:
            p.locator("#import").click()
        picker.value.set_files({
            "name": "progress.json", "mimeType": "application/json",
            "buffer": json.dumps(data, ensure_ascii=False).encode("utf-8"),
        })

    def assert_unchanged(self):
        self.assertEqual(self.export(), self.original)
        self.page.reload()
        self.assertEqual(self.export(), self.original)

    def test_bad_containers_preserve_existing_progress(self):
        for field, value in [("items", []), ("decisions", []), ("log", None), ("newIdeas", False)]:
            with self.subTest(field=field):
                self.choose({**SEED, field: value})
                expect(self.page.locator("#dialogName")).to_have_text("Импорт остановлен")
                expect(self.page.locator("#confirmLoad")).to_have_count(0)
                self.page.locator("#close").click()
                self.assert_unchanged()

    def test_cancel_preserves_progress(self):
        self.choose(SEED)
        self.page.locator("#cancelLoad").click()
        self.assert_unchanged()

    def test_preview_flags_same_counts_when_work_changes(self):
        before = deepcopy(self.original)
        before["queue"] = ["Q02", "Q01"]
        before["newIdeas"] = [
            ["L-1", "Идеи", "P2", "Рассмотреть", "Старая идея", "", "Локальная запись"],
        ]
        before["decisions"] = {"L-1": {"decision": "Оставить", "note": "Старый комментарий"}}
        self.choose(before)
        self.page.locator("#confirmLoad").click()

        incoming = deepcopy(before)
        incoming["items"]["Q01"]["done"] = [0, 1, 2, 3, 5]
        incoming["items"]["Q02"]["note"] = "<b>Скрытая заметка</b>"
        incoming["queue"].reverse()
        incoming["newIdeas"][0][4] = "Скрытая идея"
        incoming["decisions"]["L-1"]["note"] = "Скрытое решение"
        self.choose(incoming)
        summary = self.page.locator("#importSummary")
        expect(summary).to_contain_text("Рабочие данные отличаются")
        for key, counts in [("items", "2 → 2"), ("queue", "2 → 2"), ("newIdeas", "1 → 1"), ("decisions", "1 → 1")]:
            with self.subTest(key=key):
                expect(summary.locator(f'[data-summary="{key}"]')).to_contain_text(counts + " · есть изменения")
        expect(self.page.locator("#content")).not_to_contain_text("Скрыт")

    def test_preview_ignores_history_and_insignificant_item_changes(self):
        incoming = deepcopy(self.original)
        # Checklist order, record insertion order, and default records are not progress.
        incoming["items"]["Q01"]["done"].reverse()
        incoming["items"] = dict(reversed(list(incoming["items"].items())))
        incoming["items"]["Q03"] = {"done": [], "started": False, "note": ""}
        incoming["log"] = []
        incoming["base"] = "older-version"
        self.choose(incoming)
        summary = self.page.locator("#importSummary")
        expect(summary).to_contain_text("Рабочие данные совпадают")
        expect(summary.locator('[data-summary="items"]')).to_contain_text("2 → 2 · без изменений")
        expect(summary.locator("li")).to_have_count(4)
        for row in summary.locator("li").all():
            expect(row).to_contain_text("без изменений")
        expect(self.page.locator("#content")).to_contain_text("историю местных действий")
        self.page.locator("#cancelLoad").click()
        self.assert_unchanged()

    def test_preview_download_retains_unsaved_progress_on_mobile(self):
        p = self.page
        p.set_viewport_size({"width": 360, "height": 745})
        p.evaluate("""() => {
            Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
        }""")
        p.locator("#note").fill("Несохранённая заметка")
        expected = self.export()
        self.assertEqual(expected["items"]["Q02"]["note"], "Несохранённая заметка")
        self.choose(SEED)
        expect(p.locator("#cancelLoad")).to_be_focused()
        dialog = p.get_by_role("dialog", name="Заменить местные отметки?")
        self.assertTrue(dialog.evaluate("(node) => node.scrollWidth <= node.clientWidth"))
        self.assertEqual(self.download("#exportBeforeLoad"), expected)
        expect(dialog).to_be_visible()
        p.locator("#cancelLoad").focus()
        p.keyboard.press("Enter")
        expect(dialog).to_have_count(0)
        expect(p.locator("#note")).to_have_value("Несохранённая заметка")
        p.reload()
        self.assertEqual(self.export(), self.original)

    def test_storage_failure_is_atomic(self):
        self.choose(SEED)
        # Simulate a full browser store after a valid backup has been previewed.
        self.page.evaluate("""() => {
            Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
        }""")
        self.page.locator("#confirmLoad").click()
        expect(self.page.locator("#dialogName")).to_have_text("Импорт остановлен")
        self.page.locator("#close").click()
        self.assert_unchanged()

    def test_roundtrip_browser_export(self):
        p = self.page
        p.locator("#mark").click()
        p.locator("#ideas").click()
        p.locator("#addIdea").click()
        p.locator("#newTitle").fill("Тестовая идея")
        p.locator("#insert").click()
        idea = p.locator('[data-idea^="L-"]')
        idea.locator("select").select_option(label="Оставить")
        idea.locator("textarea").fill("Решение владельца")
        p.locator("#close").click()
        snapshot = self.export()
        self.assertTrue(snapshot["newIdeas"] and snapshot["decisions"] and snapshot["queue"])
        self.choose(SEED)
        p.locator("#confirmLoad").click()
        self.choose(snapshot)
        p.locator("#confirmLoad").click()
        p.reload()
        restored = self.export()
        imported_log = restored["log"].pop()
        self.assertEqual(imported_log[1:], ["JSON", "Импортированы отметки"])
        self.assertEqual(restored, snapshot)

    def test_import_persists_across_reload(self):
        # The published seed is a valid older backup without the optional collections.
        self.choose({**SEED, "queue": ["Q02"]})
        self.assertEqual(self.download("#exportBeforeLoad"), self.original)
        self.page.get_by_role("button", name="Заменить прогресс").click()
        expect(self.page.locator("#toast")).to_have_text("Прогресс загружен")
        self.page.reload()
        restored = self.export()
        self.assertEqual(restored["queue"], ["Q02"])
        self.assertEqual(restored["items"], SEED["items"])
        self.assertEqual(restored["decisions"], {})
        self.assertEqual(restored["newIdeas"], [])
        self.assertEqual([r[1:] for r in restored["log"]], [["JSON", "Импортированы отметки"]])


if __name__ == "__main__":
    unittest.main()
