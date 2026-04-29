from translator.ui_helpers import adaptation_rows, metric_rows


def test_metric_rows_convert_scores_to_percentages():
    rows = metric_rows(
        {
            "metrics": [
                {
                    "key": "semantic_accuracy",
                    "label": "语义准确率",
                    "score": 0.94,
                    "rationale": "审校问题较少",
                }
            ]
        }
    )

    assert rows == [
        {
            "metric": "语义准确率",
            "score": "94%",
            "rationale": "审校问题较少",
        }
    ]


def test_adaptation_rows_preserve_note_order():
    rows = adaptation_rows({"adaptation_notes": ["检查 RTL", "检查长度"]})

    assert rows == [{"item": 1, "note": "检查 RTL"}, {"item": 2, "note": "检查长度"}]
