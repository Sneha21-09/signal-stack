def _company(client):
    r = client.post("/api/companies", json={"name": "Acme Learning", "url": "acme.test", "industry": "Education", "context": "Helps students apply to universities abroad"})
    assert r.status_code == 201, r.text
    return client.get(f"/api/companies/{r.json()['id']}").json()


def test_validation_and_not_found_shapes(client):
    r = client.post("/api/companies", json={"name": "", "url": "x"})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"
    r = client.get("/api/companies/9999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_setup_bootstraps_profile_interview_sources(client):
    c = _company(client)
    cid = c["id"]
    assert c["bootstrap_status"] == "done"
    prof = client.get(f"/api/companies/{cid}/profile").json()
    assert "students" in prof["summary"].lower() and prof["generated_by"].startswith("heuristic")
    iv = client.get(f"/api/companies/{cid}/interview").json()
    assert iv["total"] == 10 and iv["current_question_id"]
    srcs = client.get(f"/api/companies/{cid}/sources?page_size=200").json()
    assert srcs["total"] >= 12 and all(s["status"] == "suggested" for s in srcs["items"])
    assert all(s["why_it_matters"] for s in srcs["items"])


def test_interview_followup_skip_edit(client):
    cid = _company(client)["id"]
    iv = client.get(f"/api/companies/{cid}/interview").json()
    q1 = iv["current_question_id"]
    iv = client.post(f"/api/questions/{q1}/answer", json={"text": "Students"}).json()
    assert iv["total"] == 11  # short answer -> one follow-up inserted right after
    assert iv["questions"][1]["is_followup"] and iv["current_question_id"] == iv["questions"][1]["id"]
    iv = client.post(f"/api/questions/{iv['current_question_id']}/skip").json()
    assert any(q["status"] == "skipped" for q in iv["questions"])
    iv = client.post(f"/api/questions/{q1}/answer", json={"text": "Indian students applying abroad for masters degrees"}).json()
    assert iv["total"] == 11 and iv["questions"][0]["answer"]["text"].startswith("Indian")  # edit: no new follow-up


def test_crawl_dedup_rank_brief_and_documents(client):
    cid = _company(client)["id"]
    ids = [s["id"] for s in client.get(f"/api/companies/{cid}/sources?page_size=200").json()["items"]]
    assert client.post(f"/api/companies/{cid}/crawl").status_code == 409
    assert client.post(f"/api/companies/{cid}/sources/bulk", json={"ids": ids, "status": "approved"}).json()["updated"] == len(ids)
    client.post(f"/api/companies/{cid}/crawl")
    sigs = client.get(f"/api/companies/{cid}/signals?page_size=100").json()
    titles = [s["title"] for s in sigs["items"]]
    assert sigs["total"] >= 2 and not any("Cricket" in t for t in titles)  # irrelevant item filtered
    assert sum("scholarship finder" in t for t in titles) == 1  # syndicated copies collapsed
    top = sigs["items"][0]
    detail = client.get(f"/api/signals/{top['id']}").json()
    assert detail["evidence"] and detail["fact"] and top["rank_score"] >= sigs["items"][-1]["rank_score"]
    assert {"source_reliability", "evidence_strength", "strategic_relevance"} <= set(top)
    csv = "month,revenue,complaint_reason\n" + "\n".join(f"{i},{100 + i * 10},{'refund' if i % 2 else 'delay'}" for i in range(1, 21))
    d = client.post(f"/api/companies/{cid}/documents", files={"file": ("sales.csv", csv, "text/csv")})
    assert d.status_code == 201 and d.json()["summary"]["signals_created"] >= 1
    assert client.post(f"/api/companies/{cid}/documents", files={"file": ("x.exe", b"MZ", "application/octet-stream")}).status_code == 415
    b = client.post(f"/api/companies/{cid}/briefs/generate").json()
    assert b["content"]["source_appendix"] and "Source Appendix" in b["markdown"]
    assert all(any(i == a["signal_id"] for a in b["content"]["source_appendix"]) for r in b["content"]["risks"] for i in r["signal_ids"])
    stack = client.get(f"/api/companies/{cid}/stack").json()
    assert [s["category"] for s in stack] == ["customers", "competitors", "market", "internal"]
    assert client.get(f"/api/companies/{cid}/overview").json()["kpis"]["signals_total"] >= 3


def test_context_change_regenerates(client):
    c = _company(client)
    cid = c["id"]
    old = client.get(f"/api/companies/{cid}/interview").json()["id"]
    r = client.patch(f"/api/companies/{cid}?regenerate=true", json={"industry": "Fintech payments", "context": "Online payment gateway for merchants"})
    assert r.status_code == 200
    new = client.get(f"/api/companies/{cid}/interview").json()
    assert new["id"] != old and any("payment" in q["text"].lower() for q in new["questions"])
    assert client.get(f"/api/companies/{cid}").json()["context_version"] == 2


def test_jobs_and_manual_run(client):
    cid = _company(client)["id"]
    jobs = client.get(f"/api/companies/{cid}/jobs").json()
    assert {j["job_type"] for j in jobs} == {"crawl", "weekly_brief", "monthly_audit"}
    audit = next(j for j in jobs if j["job_type"] == "monthly_audit")
    client.post(f"/api/jobs/{audit['id']}/run")
    logs = client.get(f"/api/companies/{cid}/logs").json()
    assert logs["items"][0]["job_type"] == "monthly_audit" and logs["items"][0]["status"] == "success"
