def test_create_and_list(client):
    res = client.post("/tasks", json={"title": "테스트 할 일", "tags": ["개인", "긴급"]})
    assert res.status_code == 201
    body = res.json()
    assert body["title"] == "테스트 할 일"
    assert {t["name"] for t in body["tags"]} == {"개인", "긴급"}

    res = client.get("/tasks")
    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) == 1
    assert tasks[0]["tags"]


def test_list_tasks_query_count(client, db_session):
    # 할 일 개수와 상관없이 GET /tasks 쿼리는 2번(목록 + 태그 selectinload)이어야 합니다.
    from sqlalchemy import event

    engine = db_session.get_bind()
    statements: list[str] = []

    def count(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    def list_query_count() -> int:
        statements.clear()
        event.listen(engine, "before_cursor_execute", count)
        try:
            res = client.get("/tasks")
        finally:
            event.remove(engine, "before_cursor_execute", count)
        assert res.status_code == 200
        return len(statements)

    for i in range(2):
        client.post("/tasks", json={"title": f"할 일 {i}", "tags": [f"태그{i}"]})
    db_session.expire_all()
    assert list_query_count() == 2

    for i in range(2, 5):
        client.post("/tasks", json={"title": f"할 일 {i}", "tags": [f"태그{i}"]})
    db_session.expire_all()
    assert list_query_count() == 2
