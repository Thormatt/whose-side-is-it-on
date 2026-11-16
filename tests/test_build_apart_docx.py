from analysis.build_apart_docx import parse_authors, restyle_tables, to_template_markdown

REPORT = """---
title: "A Study"
author:
  - "Ada Lovelace (independent researcher)"
  - "Grace Hopper, attorney"
  - "With Apart Research"
---

# Abstract

We tested ten assistants.

# 1. Introduction

Text.

![Pressure by data level](fig1.png){width=80%}

Table: The six cases.

# 6. Protocol

Steps.

**Code and data.** Everything is in the repository.

# References

Someone (2026).
"""


def test_should_drop_the_apart_line_when_parsing_authors():
    assert parse_authors(["Ada Lovelace (independent researcher)", "Grace Hopper, attorney", "With Apart Research"]) == [
        ("Ada Lovelace", "independent researcher"), ("Grace Hopper", "attorney")]


def test_should_move_the_abstract_into_the_abstract_block_when_it_is_a_section():
    out = to_template_markdown(REPORT)
    assert "# Abstract" not in out
    assert '::: {custom-style="Abstract"}\nWe tested ten assistants.\n:::' in out
    assert out.index("We tested ten assistants.") < out.index("# 1. Introduction")


def test_should_give_code_and_data_its_own_section_before_references():
    out = to_template_markdown(REPORT)
    assert "**Code and data.**" not in out
    assert out.index("# 6. Protocol") < out.index("# Code and Data\n\nEverything is in the repository.") < out.index("# References")


def test_should_number_figure_and_table_captions_in_order():
    out = to_template_markdown(REPORT)
    assert "![Figure 1. Pressure by data level](fig1.png){width=80%}" in out
    assert "Table: Table 1. The six cases." in out


def test_should_put_the_title_footnote_and_both_authors_in_the_header():
    out = to_template_markdown(REPORT)
    header = out[:out.index("# 1. Introduction")]
    assert "A Study^[Research conducted at the [AI x Epistemics Research Sprint]" in header
    assert "Ada Lovelace" in header and "Grace Hopper" in header and "Attorney" in header
    assert header.count("Apart Research") == 1


def test_should_leave_tables_without_the_pandoc_table_style_alone():
    figure_table = '<w:tbl><w:tblPr><w:tblStyle w:val="FigureTable"/></w:tblPr><w:tr><w:tc/></w:tr></w:tbl>'
    assert restyle_tables(figure_table) == figure_table


def test_should_keep_a_title_after_the_name_when_the_affiliation_follows():
    assert parse_authors(["Grace Hopper, Esq. (independent researcher)", "Grace Hopper, Esq., independent researcher"]) == [
        ("Grace Hopper, Esq.", "independent researcher"), ("Grace Hopper, Esq.", "independent researcher")]
