"""Check the frozen table vectors using independent named census diagrams."""
import argparse

from build import HERE, from_diagram, read, reflect, save


def audit():
    cases = read(HERE / "cases.json")
    expected = {name: row["polynomials"] for row in cases for name in row["names"]}
    result = []
    for name, poly in sorted(expected.items()):
        alexander, jones = from_diagram(name)
        if alexander != poly["alexander"]:
            raise ValueError(f"Named diagram Alexander polynomial differs for {name}")
        matches = [flag for flag, vector in (("as_printed", jones), ("reflected", reflect(jones)))
                   if vector == poly["jones"]]
        if not matches:
            raise ValueError(f"Named diagram Jones polynomial differs in both mirror conventions for {name}")
        result.append(dict(name=name, alexander=alexander, jones_as_printed=jones, jones_matches=matches))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    checked = audit()
    save("census_audit.json", checked, args.write)
    print(f"Checked full vectors from {len(checked)} independent named census diagrams")
