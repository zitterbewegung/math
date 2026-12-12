# Run in an empty scratch directory with GAP and the SmallGrp package.
# The groups and candidate class sizes come from Clark et al., Table B.1.
SizeScreen([1000000, 30]);;
WriteClasses := function(spec)
    local grp, classes, k, pts, tab, filename;
    grp := SmallGroup(spec[1], spec[2]);
    classes := Filtered(ConjugacyClasses(grp), c -> Size(c) = spec[3]);
    for k in [1..Length(classes)] do
        pts := AsSSortedList(classes[k]);
        tab := List(pts, y -> List(pts, x -> PositionSorted(pts, x^y)-1));
        filename := Concatenation("rigclass-",String(spec[1]),"-",String(spec[2]),
                                  "-",String(spec[3]),"-",String(k),".json");
        PrintTo(filename, tab, "\n");
    od;
end;;
for spec in [[320,1635,40],[168,42,42],[288,1025,48],[660,13,60],
             [576,8652,72],[504,156,72],[1512,779,84],[720,765,90],
             [1092,25,182]] do
    WriteClasses(spec);
od;
QUIT;
