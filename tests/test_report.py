# from types import SimpleNamespace

# from ingest import report

# SUMMARY = {"ingested": 497, "failed": 3, "missing": 12}
# CONTEXT = {"refetch": False, "skipped_completed": 0, "weather_coordinates": 5,
#            "run_status": "completed", "error": None}


# def fake_client(create):
#     return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


# def reply(text):
#     return lambda **kw: SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


# def test_report_has_three_numbers_and_summary(tmp_path, monkeypatch):
#     monkeypatch.setattr(report, "REPORTS_DIR", tmp_path)
#     path = report.write_report("2026-11-02", SUMMARY, CONTEXT, [], [], client=fake_client(reply("Run went fine.")))
#     text = path.read_text()

#     assert "| Customers ingested successfully | 497 |" in text
#     assert "| Customers failed | 3 |" in text
#     assert "| Intervals missing | 12 |" in text
#     assert "Run went fine." in text


# def test_report_still_written_when_llm_fails(tmp_path, monkeypatch):
#     monkeypatch.setattr(report, "REPORTS_DIR", tmp_path)
#     path = report.write_report("2026-11-02", SUMMARY, CONTEXT, [], [], client=fake_client(lambda **kw: 1 / 0))

#     assert "| Customers failed | 3 |" in path.read_text()
#     assert "Summary unavailable" in path.read_text()


# def test_report_written_without_api_key(tmp_path, monkeypatch):
#     monkeypatch.setattr(report, "REPORTS_DIR", tmp_path)
#     monkeypatch.delenv("LLM_API_KEY", raising=False)
#     path = report.write_report("2026-11-02", SUMMARY, CONTEXT, [], [])

#     assert "| Intervals missing | 12 |" in path.read_text()