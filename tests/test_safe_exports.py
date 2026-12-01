import csv
from io import StringIO

from services.safe_exports import spreadsheet_safe_csv


def test_formula_like_text_is_escaped_without_changing_signed_numbers():
    source = b'amount,description\n-20,=1+1\n+5," @SUM(1,2)"\n1,ordinary\n'
    rows = list(csv.reader(StringIO(spreadsheet_safe_csv(source).decode())))
    assert rows == [["amount", "description"], ["-20", "'=1+1"],
                    ["+5", "' @SUM(1,2)"], ["1", "ordinary"]]
