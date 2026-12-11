from app.services.markdown import render_markdown


def test_script_tag_is_not_rendered():
    html = render_markdown("<script>alert(1)</script>")
    assert "<script" not in html.lower()


def test_img_onerror_is_not_rendered_as_tag():
    html = render_markdown("<img src=x onerror=alert(1)>")
    assert "<img" not in html.lower()


def test_javascript_link_is_not_a_link():
    html = render_markdown("[click](javascript:alert(1))")
    assert 'href="javascript' not in html.lower()


def test_data_image_is_not_an_img_tag():
    html = render_markdown("![x](data:text/html;base64,PHNjcmlwdD4=)")
    assert "<img" not in html.lower()


def test_basic_markdown_features_work():
    html = render_markdown("# Title\n\n**bold** and `code`\n\n- a\n- b\n\n| h |\n|---|\n| c |\n")
    assert "<h1>Title</h1>" in html
    assert "<strong>bold</strong>" in html
    assert "<code>code</code>" in html
    assert "<li>a</li>" in html
    assert "<table>" in html


def test_https_link_is_kept():
    html = render_markdown("[site](https://example.com)")
    assert 'href="https://example.com"' in html
