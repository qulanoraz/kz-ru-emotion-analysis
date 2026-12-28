import pytest

from backend.app.core.errors import ApiError
from backend.app.services.parser import read_texts


@pytest.mark.parametrize("header", ["text", "Review", "Отзыв", "ПІКІР"])
def test_text_column_is_detected(header):                                     # TC-UNIT-06
    assert read_texts(f"id,{header}\n1,сәлем\n".encode(), "a.csv") == ("csv", ["сәлем"], header)


def test_named_column_quotes_and_bom():
    data = '\ufeffid;msg\n1;"бір; екі\nүш"\n2;\n'.encode()
    assert read_texts(data, "a.CSV", "msg")[1] == ["бір; екі\nүш", ""]


def test_unknown_column_lists_headers():
    with pytest.raises(ApiError) as e:
        read_texts(b"a,b\n1,2\n", "a.csv", "c")
    assert e.value.details == {"available_columns": ["a", "b"]}
