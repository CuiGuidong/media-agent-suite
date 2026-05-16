def test_import_app() -> None:
    from apps.api.main import create_app
    app = create_app()
    assert app.title == "media-agent-suite"
