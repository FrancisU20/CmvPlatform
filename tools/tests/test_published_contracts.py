from repo_tools.published_contracts import contract_violations


def test_contract_violations_changed_or_removed_published_schema_reported() -> None:
    published = {"a.v1.schema.json": b"{}", "b.v1.schema.json": b"{}", "c.v1.schema.json": b"{}"}
    current = {"a.v1.schema.json": b"{}", "b.v1.schema.json": b'{"changed": true}', "d.v1.schema.json": b"{}"}

    assert contract_violations(published, current) == ["b.v1.schema.json", "c.v1.schema.json"]
