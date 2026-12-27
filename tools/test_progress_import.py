"""Offline UI regression tests. Requires Python Playwright and Chromium (see docs/WORKFLOW.md)."""
import csv
import json
from copy import deepcopy
import os
from pathlib import Path
import unittest

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SEED = json.loads((ROOT / "map/progress.json").read_text(encoding="utf-8"))
# Keep a Cyrillic place name in exports, imports and cross-language handoffs.
LOCAL_NOTE = "Local note about Пушкина 29"


class ProgressImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        engine = sync_playwright().start()
        cls.addClassCleanup(engine.stop)
        cls.browser = engine.chromium.launch(executable_path=os.environ.get("CHROMIUM"))
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        context = self.browser.new_context(offline=True, viewport={"width": 1440, "height": 900})
        self.addCleanup(context.close)
        self.page = context.new_page()
        self.page.goto((ROOT / "index.html").as_uri() + "?lang=ru#Q02")
        self.page.get_by_role("button", name="Заметки", exact=True).click()
        self.page.locator("#note").fill(LOCAL_NOTE)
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

    def peer_with_note_visible(self):
        peer = self.page.context.new_page()
        self.addCleanup(peer.close)
        peer.goto(self.page.url)
        peer.get_by_role("button", name="Заметки", exact=True).click()
        return peer

    def test_local_agent_prompt_stays_english_in_both_languages(self):
        p = self.page
        prompts = []
        for language in ("ru", "en"):
            p.goto((ROOT / "index.html").as_uri() + f"?lang={language}#Q02")
            p.evaluate("Object.defineProperty(navigator, 'clipboard', {value: null, configurable: true})")
            p.locator("#sources").click()
            p.locator("#missing").click()
            p.locator("#giveLocal").click()
            prompts.append(p.locator("#job").input_value())
        self.assertEqual(prompts[0], prompts[1])
        self.assertIn("Never publish, sign in or bypass restrictions.", prompts[0])
        self.assertIn("Exclude children’s faces and license plates.", prompts[0])

    def test_english_and_russian_share_progress_and_decision_keys(self):
        p = self.page
        url = (ROOT / "index.html").as_uri()
        p.goto(url + "?lang=en#Q02")
        expect(p.locator("#reportOpen")).to_have_text("Progress")
        p.get_by_role("button", name="Notes", exact=True).click()
        expect(p.locator("#note")).to_have_value(self.original["items"]["Q02"]["note"])
        p.locator("#find").fill("Pushkina 29")
        expect(p.locator("#hits button").first).to_contain_text("Q01")
        p.locator("#find").fill("")
        p.locator("#ideas").click()
        p.locator("#addIdea").click()
        p.locator("#newTitle").fill("Survey note")
        p.locator("#newText").fill("Compare two views")
        p.locator("#insert").click()
        card = p.locator('[data-idea^="L-"]').last
        card.locator("select").select_option(label="Keep")
        p.locator("#close").click()
        exported = self.export()
        p.goto(url + "?lang=ru#Q02")
        self.assertEqual(self.export(), exported)
        p.goto(url + "?lang=en#Q02")
        self.choose(exported)
        expect(p.locator("#importSummary")).to_contain_text("Work data matches")
        p.locator("#cancelLoad").click()
        p.locator("#ideas").click()
        expect(card.locator("option:checked")).to_have_text("Keep")
        p.locator("#close").click()
        p.locator("#reportOpen").click()
        expect(p.locator("#reportTitle")).to_have_text("School No. 1")
        expect(p.locator("#reportScore")).to_have_text("5 of 10")
        expect(p.locator("#currentCell")).to_contain_text("Awaiting acceptance")

    def test_sector_inventory_and_photo_evidence(self):
        p = self.page
        p.locator("#reportOpen").click()
        expect(p.locator("#coverageGrid button")).to_have_count(9)
        p.locator("#coverageGrid button").nth(4).click()
        expect(p.locator("#surveyRows button")).to_have_count(14)
        expect(p.locator("#plot .tree")).to_have_count(37)
        expect(p.locator("#plot .bush")).to_have_count(41)
        p.locator('[data-group="bush"]').click()
        p.locator("#stage").select_option("match")
        p.locator("#evidence button[type=submit]").click()
        expect(p.locator("#recordStatus")).to_contain_text("HTTPS")
        p.locator("#sourceUrl").fill("https://example.org/photo.jpg")
        p.locator("#photoDate").fill("2026-09-05")
        p.locator("#finding").fill("Right of the entrance")
        p.locator("#evidence button[type=submit]").click()
        expect(p.locator("#plot .confirmed")).to_have_count(1)
        p.reload()
        p.locator("#detailButton").click()
        p.locator('[data-group="bush"]').click()
        expect(p.locator("#finding")).to_have_value("Right of the entrance")
        p.locator("#close").click()
        changed = self.export()
        self.assertEqual(changed["items"]["Q01"]["done"], SEED["items"]["Q01"]["done"])
        self.assertTrue(next(iter(changed["survey"])).startswith("Q01:B2:bush-"))
        self.choose(self.original)
        expect(p.locator('[data-summary="survey"]')).to_contain_text("1 → 0")
        p.locator("#confirmLoad").click()
        self.choose(changed)
        p.locator("#addMissing").click()
        self.assertEqual(self.export()["survey"], changed["survey"])

    def test_new_sector_point_and_unsafe_url(self):
        p = self.page
        p.get_by_role("button", name="Чек-лист", exact=True).click()
        p.locator("#detailButton").click()
        p.locator('[data-area="C3"]').click()
        p.locator("#sectorMap").click(position={"x": 80, "y": 100})
        p.locator("#finding").fill("Path to the gate")
        p.locator("#evidence button[type=submit]").click()
        p.locator("#close").click()
        snapshot = self.export()
        point = next(iter(snapshot["survey"]))
        self.assertTrue(point.startswith("Q02:C3:point-"))
        self.assertEqual(snapshot["survey"][point]["note"], "Path to the gate")
        invalid = deepcopy(snapshot)
        invalid["survey"][point]["source"] = "javascript:alert(1)"
        self.choose(invalid)
        expect(p.locator("#content")).to_contain_text("Неподходящий файл")
        p.locator("#close").click()
        self.assertEqual(self.export(), snapshot)

    def test_live_refresh_and_disconnect_never_change_local_checks(self):
        p = self.page
        state = dict(schema=1, main="a"*40, records={}, accepted={"Q01": [0, 1, 2, 3, 4]})
        p.route("https://raw.githubusercontent.com/**", lambda route: route.fulfill(
            json=state, headers={"Access-Control-Allow-Origin": "*"}))
        p.locator("#reportOpen").click()
        p.locator("#syncNow").click()
        expect(p.locator("#available")).to_have_text("Свободно 10 из 10")
        p.locator("#jobs button").first.click()
        expect(p.locator("#copyOne")).to_be_visible()
        state["records"]["Q02"] = dict(cell="Q02", phase="model", message="Q02 <updated>",
            sectors=["B2"], evidence="", sha="b"*40, branch=True, time="2026-12-26T09:00:00Z")
        p.locator("#syncNow").click()
        expect(p.locator("#available")).to_have_text("Свободно 9 из 10")
        expect(p.locator("#currentCell")).to_contain_text("Q02 <updated>")
        expect(p.locator("#copyOne")).not_to_be_visible()
        state["schema"] = 2
        p.locator("#syncNow").click()
        expect(p.locator("#network")).to_contain_text("Нет связи")
        expect(p.locator("#copyAllJobs")).to_be_disabled()
        expect(p.locator("#currentCell")).to_contain_text("Q02 <updated>")
        p.keyboard.press("Escape")
        self.assertEqual(self.export(), self.original)

    def test_report_filters_views_and_round_trip(self):
        page = self.page
        page.locator("#reportOpen").click()
        report = page.locator("#report")
        expect(report).to_be_visible()
        published = SEED["items"]["Q01"]["done"]
        expect(report.locator(".mark.ok")).to_have_count(len(published))
        expect(report.locator(".checks details")).to_have_count(len(SEED["tests"]))
        atlas = json.loads((ROOT / "map/atlas.json").read_text(encoding="utf-8"))
        tasks = [row for row in atlas["tasks"] if row[1] == "Q01"]
        for label, rows in [
            ("Открытые", [row for row in tasks if row[3] != "done"]),
            ("Срочные", [row for row in tasks if row[2] == "P0" and row[3] != "done"]),
            ("Готово", [row for row in tasks if row[3] == "done"]),
            ("Все", tasks),
        ]:
            report.get_by_role("button", name=label).click()
            self.assertEqual(report.locator(".taskid").all_text_contents(), [row[0] for row in rows])
        page.locator("#nextView").click()
        expect(page.locator("#reportImage")).to_have_attribute("alt", "У ворот")
        page.keyboard.press("Escape")
        expect(report).not_to_be_visible()
        expect(page.locator("#note")).to_have_value(LOCAL_NOTE)
        self.assertEqual(self.export(), self.original)
        page.goto((ROOT / "index.html").as_uri() + "?lang=ru#progress")
        page.reload()
        expect(report).to_be_visible()
        page.locator("#showNeighbor").click()
        expect(report).not_to_be_visible()
        expect(page).to_have_url((ROOT / "index.html").as_uri() + "?lang=ru#Q02")

    def test_stale_autosave_keeps_note_and_checklist_draft(self):
        p = self.page
        peer = self.peer_with_note_visible()
        peer.locator("#note").fill("Saved in the other tab")

        note = p.locator("#note")
        note.fill("Draft in this tab")
        expect(note).to_be_focused()
        expect(p.locator("#saveWarningText")).to_contain_text("прогресс в хранилище изменился")
        expect(p.locator("#saveWarningText")).to_contain_text("обновите страницу")
        expect(p.locator("#modal")).not_to_be_visible()
        warning = p.locator("#saveWarning")
        self.assertTrue(warning.evaluate("(node) => node.scrollWidth <= node.clientWidth"))
        p.get_by_role("button", name="Чек-лист", exact=True).click()
        p.locator("#test5").check()
        expect(p.locator("#test5")).to_be_checked()

        draft = self.download("#exportUnsaved")
        self.assertEqual(draft["items"]["Q02"]["note"], "Draft in this tab")
        self.assertEqual(draft["items"]["Q02"]["done"], [5])
        p.reload()
        saved = self.export()
        self.assertEqual(saved["items"]["Q02"]["note"], "Saved in the other tab")
        self.assertEqual(saved["items"]["Q02"]["done"], [])
        expect(warning).not_to_be_visible()

    def test_stale_decision_autosave_warns_inside_editor_and_exports_draft(self):
        p = self.page
        p.locator("#ideas").click()
        idea = p.locator("[data-idea]").first
        identifier = idea.get_attribute("data-idea")
        peer = self.peer_with_note_visible()
        peer.locator("#note").fill("Saved in the other tab")

        note = idea.locator("textarea")
        note.fill("Draft decision")
        expect(note).to_be_focused()
        expect(p.locator("#modalSaveWarningText")).to_contain_text("прогресс в хранилище изменился")
        draft = self.download("#exportUnsavedModal")
        self.assertEqual(draft["decisions"][identifier]["note"], "Draft decision")
        expect(p.get_by_role("dialog", name="Замысел")).to_be_visible()

        p.reload()
        saved = self.export()
        self.assertEqual(saved["items"]["Q02"]["note"], "Saved in the other tab")
        self.assertNotIn(identifier, saved["decisions"])

    def test_autosave_reports_denied_write_and_recovers(self):
        p = self.page
        p.evaluate("""() => {
            const write = Storage.prototype.setItem;
            Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
            window.enableProgressWrites = () => { Storage.prototype.setItem = write; };
        }""")
        note = p.locator("#note")
        note.fill("Unsaved entry")
        expect(p.locator("#saveWarningText")).to_contain_text("Не удалось записать прогресс")
        self.assertEqual(self.download("#exportUnsaved")["items"]["Q02"]["note"], "Unsaved entry")
        peer = self.peer_with_note_visible()
        expect(peer.locator("#note")).to_have_value(LOCAL_NOTE)

        p.evaluate("window.enableProgressWrites()")
        note.fill("Saved entry")
        expect(p.locator("#saveWarning")).not_to_be_visible()
        p.reload()
        self.assertEqual(self.export()["items"]["Q02"]["note"], "Saved entry")

    def test_autosave_refuses_unavailable_storage_read(self):
        p = self.page
        p.evaluate("""() => {
            Storage.prototype.getItem = () => { throw new DOMException('Blocked', 'SecurityError'); };
        }""")
        p.locator("#note").fill("Draft with storage blocked")
        expect(p.locator("#saveWarningText")).to_contain_text("Не удалось прочитать хранилище браузера")
        self.assertEqual(self.download("#exportUnsaved")["items"]["Q02"]["note"], "Draft with storage blocked")
        p.reload()
        self.assertEqual(self.export(), self.original)

    def assert_import_stopped(self, reason):
        self.page.locator("#confirmLoad").click()
        expect(self.page.locator("#dialogName")).to_have_text("Импорт остановлен")
        expect(self.page.locator("#content")).to_contain_text(reason)
        expect(self.page.locator("#confirmLoad")).to_have_count(0)
        expect(self.page.locator("#cancelConflict")).to_be_focused()

    def test_stale_before_preview_can_export_unsaved_note_without_overwriting_peer(self):
        p = self.page
        p.evaluate("""() => {
            Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
        }""")
        p.locator("#note").fill("Unsaved entry in the first tab")
        peer = self.peer_with_note_visible()
        expect(peer.locator("#note")).to_have_value(LOCAL_NOTE)
        peer.locator("#note").fill("Entry from the second tab")

        self.choose(SEED)
        self.assert_import_stopped("Прогресс в хранилище браузера изменился")
        expect(p.locator("#content")).to_contain_text("обновите страницу")
        snapshot = self.download("#exportAfterConflict")
        self.assertEqual(snapshot["items"]["Q02"]["note"], "Unsaved entry in the first tab")
        dialog = p.get_by_role("dialog", name="Импорт остановлен")
        expect(dialog).to_be_visible()
        self.assertTrue(dialog.evaluate("(node) => node.scrollWidth <= node.clientWidth"))
        p.locator("#cancelConflict").click()
        expect(p.locator("#note")).to_have_value("Unsaved entry in the first tab")
        p.reload()
        self.assertEqual(self.export()["items"]["Q02"]["note"], "Entry from the second tab")

    def test_peer_changes_after_preview_stop_import(self):
        self.choose(SEED)
        peer = self.peer_with_note_visible()
        peer.locator("#note").fill("New entry while preview is open")
        self.assert_import_stopped("Прогресс в хранилище браузера изменился")
        self.assertEqual(self.download("#exportAfterConflict"), self.original)
        self.page.locator("#cancelConflict").click()
        self.page.reload()
        self.assertEqual(self.export()["items"]["Q02"]["note"], "New entry while preview is open")

    def test_import_stops_if_storage_cannot_be_read(self):
        self.choose(SEED)
        self.page.evaluate("""() => {
            Storage.prototype.getItem = () => { throw new DOMException('Blocked', 'SecurityError'); };
        }""")
        self.assert_import_stopped("Не удалось сверить прогресс с хранилищем браузера")
        self.assertEqual(self.download("#exportAfterConflict"), self.original)
        self.page.locator("#cancelConflict").click()
        self.assert_unchanged()

    def test_import_stops_when_startup_storage_snapshot_was_unavailable(self):
        p = self.page
        p.add_init_script("""(() => {
            const read = Storage.prototype.getItem;
            Storage.prototype.getItem = () => { throw new DOMException('Blocked', 'SecurityError'); };
            window.enableStorageReads = () => { Storage.prototype.getItem = read; };
        })()""")
        p.reload()
        p.evaluate("window.enableStorageReads()")
        p.get_by_role("button", name="Заметки", exact=True).click()
        p.locator("#note").fill("Edit without an initial snapshot")
        expect(p.locator("#saveWarningText")).to_contain_text("Не удалось прочитать хранилище браузера")
        self.choose(SEED)
        self.assert_import_stopped("Не удалось сверить прогресс с хранилищем браузера")
        persisted = p.evaluate("JSON.parse(localStorage.getItem('tavda-q01-tracker-v1'))")
        self.assertEqual(persisted["items"]["Q02"]["note"], LOCAL_NOTE)

    def test_import_works_after_reading_empty_or_malformed_storage(self):
        for raw in (None, "{malformed"):
            with self.subTest(raw=raw):
                self.page.evaluate("""raw => {
                    const key = 'tavda-q01-tracker-v1';
                    if (raw === null) localStorage.removeItem(key);
                    else localStorage.setItem(key, raw);
                }""", raw)
                self.page.reload()
                self.choose({**SEED, "queue": ["Q02"]})
                self.page.locator("#confirmLoad").click()
                expect(self.page.locator("#toast")).to_have_text("Прогресс загружен")
                self.page.reload()
                self.assertEqual(self.export()["queue"], ["Q02"])

    def test_additive_import_keeps_current_data_and_adds_only_missing_records(self):
        p = self.page
        p.set_viewport_size({"width": 320, "height": 720})

        def idea(identifier, title):
            # Preserve the v1 group, decision and source keys in both locales.
            return [identifier, "Идеи", "P2", "Рассмотреть", title, "", "Локальная запись"]

        current = deepcopy(self.original)
        current["base"] = "current-version"
        current["items"].pop("Q04", None)  # Missing locally even when included in the published preview.
        current["items"]["Q03"] = {"done": [], "started": False, "note": ""}
        current["queue"] = ["Q02", "Q04"]
        current["newIdeas"] = [idea("L-1", "Old idea"), idea("L-2", "Same idea")]
        current["decisions"] = {"I-01": {"decision": "Оставить", "note": "Old decision"}}
        self.choose(current)
        p.locator("#confirmLoad").click()
        before = self.export()

        incoming = deepcopy(current)
        incoming["base"] = "incoming-version"
        incoming["log"] = []
        incoming["items"]["Q02"]["note"] = "Someone else’s private note"
        incoming["items"]["Q03"] = {"done": [1], "started": True, "note": "Leave the empty record alone"}
        incoming["items"]["Q04"] = {"done": [2], "started": True, "note": "New private note"}
        incoming["queue"] = ["Q04", "Q06", "Q02", "Q05", "Q06"]
        incoming["newIdeas"] = [
            idea("L-1", "Different idea"), idea("L-2", "Same idea"),
            idea("L-3", "First new idea"), idea("L-3", "Duplicate"), idea("L-4", "Unambiguous idea"),
        ]
        incoming["decisions"] = {
            "I-01": {"decision": "Убрать", "note": "Do not replace this decision"},
            "L-1": {"decision": "Убрать", "note": "For a different idea"},
            "L-2": {"decision": "Оставить", "note": "For the same idea"},
            "L-3": {"decision": "Оставить", "note": "For an ambiguous idea"},
            "L-4": {"decision": "Оставить", "note": "For a new idea"},
        }
        self.choose(incoming)
        dialog = p.get_by_role("dialog", name="Импорт прогресса")
        expect(p.locator("#cancelLoad")).to_be_focused()
        expect(p.locator("#additivePreview")).to_contain_text("Квадраты: 1 · В очередь: 2 · Решения: 2 · Идеи: 2")
        expect(p.locator("#additivePreview")).to_contain_text("Пропущено решений для разных идей с одинаковым ID: 2")
        expect(dialog).not_to_contain_text("private note")
        self.assertTrue(dialog.evaluate("(node) => node.scrollWidth <= node.clientWidth"))
        self.assertEqual(self.download("#exportBeforeLoad"), before)

        p.get_by_role("button", name="Добавить недостающее").click()
        expect(p.locator("#toast")).to_have_text("Недостающий прогресс добавлен")
        expected = deepcopy(before)
        expected["items"]["Q04"] = incoming["items"]["Q04"]
        expected["queue"] += ["Q06", "Q05"]
        expected["newIdeas"] += [idea("L-3", "First new idea"), idea("L-4", "Unambiguous idea")]
        expected["decisions"].update({key: incoming["decisions"][key] for key in ("L-2", "L-4")})
        p.reload()
        self.assertEqual(self.export(), expected)

    def test_additive_no_op_does_not_write(self):
        p = self.page
        p.evaluate("""() => {
            const write = Storage.prototype.setItem;
            window.progressWrites = 0;
            Storage.prototype.setItem = function(...args) {
                window.progressWrites++;
                return write.apply(this, args);
            };
        }""")
        self.choose(self.original)
        expect(p.locator("#additivePreview")).to_contain_text("Добавлять нечего")
        expect(p.locator("#addMissing")).to_be_disabled()
        expect(p.locator("#confirmLoad")).to_be_enabled()
        p.locator("#addMissing").evaluate("(button) => button.click()")
        self.assertEqual(p.evaluate("window.progressWrites"), 0)
        p.locator("#cancelLoad").click()
        self.assert_unchanged()

    def test_additive_import_stops_if_peer_saves_after_preview(self):
        p = self.page
        self.choose({**SEED, "queue": ["Q06"]})
        peer = self.peer_with_note_visible()
        peer.locator("#note").fill("Saved in the other tab")
        p.locator("#addMissing").click()
        expect(p.locator("#dialogName")).to_have_text("Импорт остановлен")
        expect(p.locator("#content")).to_contain_text("Прогресс в хранилище браузера изменился")
        self.assertEqual(self.download("#exportAfterConflict"), self.original)
        p.locator("#cancelConflict").click()
        p.reload()
        progress = self.export()
        self.assertEqual(progress["items"]["Q02"]["note"], "Saved in the other tab")
        self.assertEqual(progress["queue"], self.original["queue"])

    def test_additive_import_is_atomic_on_write_failure(self):
        p = self.page
        self.choose({**SEED, "queue": ["Q06"]})
        p.evaluate("""() => {
            Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
        }""")
        p.locator("#addMissing").click()
        expect(p.locator("#dialogName")).to_have_text("Импорт остановлен")
        expect(p.locator("#content")).to_contain_text("Не удалось записать файл")
        p.locator("#close").click()
        self.assert_unchanged()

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
            ["L-1", "Идеи", "P2", "Рассмотреть", "Old idea", "", "Локальная запись"],
        ]
        before["decisions"] = {"L-1": {"decision": "Оставить", "note": "Old comment"}}
        self.choose(before)
        self.page.locator("#confirmLoad").click()

        incoming = deepcopy(before)
        incoming["items"]["Q01"]["done"] = [0, 1, 2, 3, 5]
        incoming["items"]["Q02"]["note"] = "<b>Hidden note</b>"
        incoming["queue"].reverse()
        incoming["newIdeas"][0][4] = "Hidden idea"
        incoming["decisions"]["L-1"]["note"] = "Hidden decision"
        self.choose(incoming)
        summary = self.page.locator("#importSummary")
        expect(summary).to_contain_text("Рабочие данные отличаются")
        n = len(before["items"])
        for key, counts in [("items", f"{n} → {n}"), ("queue", "2 → 2"), ("newIdeas", "1 → 1"), ("decisions", "1 → 1")]:
            with self.subTest(key=key):
                expect(summary.locator(f'[data-summary="{key}"]')).to_contain_text(counts + " · есть изменения")
        expect(self.page.locator("#content")).not_to_contain_text("Hidden")

    def test_preview_ignores_history_and_insignificant_item_changes(self):
        incoming = deepcopy(self.original)
        # Checklist order, record insertion order, and default records are not progress.
        incoming["items"]["Q01"]["done"].reverse()
        incoming["items"] = dict(reversed(list(incoming["items"].items())))
        n = len(incoming["items"])
        with (ROOT / "map/cells.csv").open(encoding="utf-8-sig") as cells:
            unused = next(row["id"] for row in csv.DictReader(cells) if row["id"] not in incoming["items"])
        incoming["items"][unused] = {"done": [], "started": False, "note": ""}
        incoming["log"] = []
        incoming["base"] = "older-version"
        self.choose(incoming)
        summary = self.page.locator("#importSummary")
        expect(summary).to_contain_text("Рабочие данные совпадают")
        expect(summary.locator('[data-summary="items"]')).to_contain_text(f"{n} → {n} · без изменений")
        expect(summary.locator("li")).to_have_count(4)
        for row in summary.locator("li").all():
            expect(row).to_contain_text("без изменений")
        expect(self.page.locator("#content")).to_contain_text("историю местных действий")
        self.page.locator("#cancelLoad").click()
        self.assert_unchanged()

    def test_preview_download_retains_unsaved_progress(self):
        p = self.page
        p.evaluate("""() => {
            Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
        }""")
        p.locator("#note").fill("Unsaved note")
        expected = self.export()
        self.assertEqual(expected["items"]["Q02"]["note"], "Unsaved note")
        self.choose(SEED)
        expect(p.locator("#cancelLoad")).to_be_focused()
        dialog = p.get_by_role("dialog", name="Импорт прогресса")
        self.assertTrue(dialog.evaluate("(node) => node.scrollWidth <= node.clientWidth"))
        self.assertEqual(self.download("#exportBeforeLoad"), expected)
        expect(dialog).to_be_visible()
        p.locator("#cancelLoad").focus()
        p.keyboard.press("Enter")
        expect(dialog).to_have_count(0)
        expect(p.locator("#note")).to_have_value("Unsaved note")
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

    def test_checklist_translation_preserves_indices_and_selected_handoff(self):
        # The reader keys completion by position, even with older display text.
        legacy = deepcopy(self.original)
        legacy["tests"][0][0] = "Earlier label"
        legacy["items"]["Q02"]["done"] = [0, 9]
        self.choose(legacy)
        self.page.locator("#exportBeforeLoad").click()
        self.page.get_by_role("button", name="Заменить прогресс").click()
        self.page.reload()
        restored = self.export()
        self.assertEqual(restored["items"], legacy["items"])
        self.assertEqual(restored["tests"], SEED["tests"])
        self.page.locator("#agent").click()
        with self.page.expect_download() as download:
            self.page.locator("#handoff").click()
        packet = json.loads(download.value.path().read_text(encoding="utf-8"))
        self.assertEqual(packet["schema"], "tavda-handoff-v1")
        self.assertEqual(packet["selected"], "Q02")
        self.assertEqual(packet["progress"]["items"], legacy["items"])
        self.assertIn(legacy["items"]["Q02"]["note"], packet["prompt"])
        self.assertNotIn(SEED["tests"][0][1], packet["prompt"])
        self.assertIn(SEED["tests"][1][1], packet["prompt"])
        self.assertNotIn(SEED["tests"][9][1], packet["prompt"])

    def test_roundtrip_browser_export(self):
        p = self.page
        p.locator("#mark").click()
        p.locator("#ideas").click()
        p.locator("#addIdea").click()
        p.locator("#newTitle").fill("Test idea")
        p.locator("#insert").click()
        idea = p.locator('[data-idea^="L-"]')
        idea.locator("select").select_option(label="Оставить")
        idea.locator("textarea").fill("Owner’s decision")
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
