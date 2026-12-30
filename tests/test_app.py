from streamlit.testing.v1 import AppTest
from src.analytics import ROOT

def test_initial_render_and_filters():
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=60).run()
    assert not app.exception
    assert app.metric[3].value == '2.99%'
    app.selectbox[0].select('Active').run()
    assert not app.exception
    assert any('70,054' in c.value for c in app.caption)
    app.multiselect[0].set_value([]).run()
    assert not app.exception
    assert any('No observations' in w.value for w in app.warning)

def test_invalid_upload_has_readable_error():
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=60).run()
    app.file_uploader[0].upload('bad.csv',b'wrong,column\n1,2').run()
    assert not app.exception
    assert 'Missing required columns' in app.error[0].value
