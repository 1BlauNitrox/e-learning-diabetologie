// Queries of graph v2 for prototype/metric/ketonkoerper.json (docs/graph/metric.md#queries).
// Conventions, so that the adapter scores the answer and not the question:
// - Concepts that the question names are matched, not returned.
// - Role edges are returned only where the question asks for a value.
// - The EVIDENCE segments of every statement used are returned, so that the sources are scored.

// Q01 start: 6GUsL3Ry7h3
MATCH (:Section {chapter: 3})-[:CONTAINS]->(sl:Slide)
RETURN sl

// Q02 start: concept:SGLT2-Inhibitor
MATCH (g:Segment)-[:MENTIONS]->(:Concept {name: "SGLT2-Inhibitor"})
RETURN g

// Q03 start: concept:Typ2-Diabetes
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT|CONDITION]->(:Concept {name: "Typ2-Diabetes"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN g

// Q04 start: concept:ß-Hydroxybutyrat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "ß-Hydroxybutyrat"}),
      (s)-[:CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WITH r, o, g, 2.0 AS x
// The constraint of the statement holds for the given value.
WHERE r.unit = "mmol/l" AND (
         (r.operator = ">" AND x > r.value) OR (r.operator = ">=" AND x >= r.value)
      OR (r.operator = "<" AND x < r.value) OR (r.operator = "<=" AND x <= r.value)
      OR (r.operator = "=" AND x = r.value)
      OR (r.operator = "between" AND r.value <= x AND x <= r.value_max))
RETURN o, g

// Q05 start: concept:ß-Hydroxybutyrat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "ß-Hydroxybutyrat"}),
      (s)-[:CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WITH r, o, g, 0.6 AS x
WHERE r.unit = "mmol/l" AND (
         (r.operator = ">" AND x > r.value) OR (r.operator = ">=" AND x >= r.value)
      OR (r.operator = "<" AND x < r.value) OR (r.operator = "<=" AND x <= r.value)
      OR (r.operator = "=" AND x = r.value)
      OR (r.operator = "between" AND r.value <= x AND x <= r.value_max))
RETURN o, g

// Q06 start: concept:ß-Hydroxybutyrat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "ß-Hydroxybutyrat"}),
      (s)-[:CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:OBJECT]->(:Concept {name: "medizinischer Notfall"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, g

// Q07 start: concept:mittlere Entgleisung
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept),
      (s)-[:CONDITION]->(:Concept {name: "Urin"}),
      (s)-[:OBJECT]->(:Concept {name: "mittlere Entgleisung"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, g

// Q08 start: concept:ß-Hydroxybutyrat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "ß-Hydroxybutyrat"}),
      (s)-[:CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:OBJECT]->(f:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
// The constraint holds for every value over 3 mmol/l.
WHERE r.unit = "mmol/l" AND r.operator IN [">", ">="] AND r.value <= 3
MATCH (t:Statement)-[:SUBJECT]->(f), (t)-[:OBJECT]->(o:Concept), (t)-[:EVIDENCE]->(h:Segment)
RETURN o, g, h

// Q09 start: concept:Acetoacetat
MATCH (m:Statement {predicate: "MEASURES"})-[:OBJECT]->(:Concept {name: "Acetoacetat"}),
      (m)-[:CONDITION]->(:Concept {name: "Urin"}),
      (m)-[:SUBJECT]->(test:Concept)
MATCH (s:Statement {predicate: "INTERFERES_WITH"})-[:OBJECT]->(test),
      (s)-[r:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
// A negative result is affected by interferences without a direction and by those that make it falsely negative.
WHERE r.qualifier IS NULL OR toLower(r.qualifier) CONTAINS "negativ"
RETURN c, g

// Q10 start: concept:Typ1-Diabetes
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Typ1-Diabetes"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[r:CONDITION]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, c, g

// Q11 start: concept:Typ2-Diabetes
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Typ2-Diabetes"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[n:CONDITION]->(:Concept {name: "SGLT2-Inhibitor"}),
      (s)-[:CONDITION]->(:Concept {name: "Krankheitsgefühl"}),
      (s)-[r:CONDITION]->(:Concept {name: "Blutzucker"}),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE coalesce(n.negated, false) = false
RETURN r, g

// Q12 start: concept:Ketonkörpermessung
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[:CONDITION]->(:Concept {name: "Schwangerschaft"}),
      (s)-[:OBJECT]->(f:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE r.operator = "=" AND toLower(r.value) = "positiv"
MATCH (t:Statement {predicate: "INDICATION_FOR"})-[:CONDITION]->(f),
      (t)-[:SUBJECT|CONDITION]->(:Concept {name: "Schwangerschaft"}),
      (t)-[:OBJECT]->(o:Concept),
      (t)-[:EVIDENCE]->(h:Segment)
RETURN o, g, h

// Q13 start: concept:Acetoacetat
MATCH (s:Statement {predicate: "MEASURED_IN"})-[:SUBJECT]->(:Concept {name: "Acetoacetat"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN o, g

// Q14 start: concept:Acetyl-CoA
MATCH (s:Statement {predicate: "CONVERTED_TO"})-[:SUBJECT]->(:Concept {name: "Acetyl-CoA"}),
      (s)-[:CONDITION]->(:Concept {name: "Oxalacetat"}),
      (s)-[:OBJECT]->(p:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
// Second step: what the product is turned into, or which kinds of it there are.
OPTIONAL MATCH (t:Statement)-[:SUBJECT|OBJECT]->(p)
WHERE (t.predicate = "CONVERTED_TO" AND EXISTS { (t)-[:SUBJECT]->(p) })
   OR (t.predicate = "IS_A" AND EXISTS { (t)-[:OBJECT]->(p) })
OPTIONAL MATCH (t)-[:SUBJECT|OBJECT]->(x:Concept) WHERE x <> p
OPTIONAL MATCH (t)-[:EVIDENCE]->(h:Segment)
RETURN p, g, x, h

// Q15 start: concept:Diabetische Ketoazidose
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Diabetische Ketoazidose"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN o, g

// Q16 start: concept:Ketonkörper
MATCH (s:Statement)-[:OBJECT]->(:Concept {name: "Ketonkörper"}),
      (s)-[:SUBJECT]->(a:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE s.predicate IN ["CAUSES", "CONVERTED_TO", "PRODUCES", "INCREASES"]
// What the conditions of the formation depend on.
OPTIONAL MATCH (s)-[:CONDITION]->(c:Concept)
OPTIONAL MATCH (d:Statement {predicate: "DECREASES"})-[:OBJECT]->(c),
               (d)-[:SUBJECT]->(b:Concept),
               (d)-[:EVIDENCE]->(h:Segment)
RETURN a, c, b, g, h

// Q17 not answerable: v2 stores value constraints only on SUBJECT and CONDITION edges; the amount of Glukose (bis zu 70 g pro Tag) is only in the text of S083 (docs/graph/v2.md#limits-and-open-points)

// Q18 not answerable: v2 has no predicate for the share of a substance in a group; logged as no_predicate on slide 3.1

// Q19 start: concept:Acetoacetat
MATCH (m:Statement {predicate: "MEASURES"})-[:OBJECT]->(:Concept {name: "Acetoacetat"}),
      (m)-[:CONDITION]->(:Concept {name: "Urin"}),
      (m)-[:SUBJECT]->(test:Concept)
MATCH (s:Statement {predicate: "INTERFERES_WITH"})-[:OBJECT]->(test),
      (s)-[r:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE toLower(r.qualifier) CONTAINS "falsch positiv"
RETURN c, g

// Q20 start: concept:SGLT2-Inhibitor
MATCH (s:Statement)-[:SUBJECT]->(:Concept {name: "SGLT2-Inhibitor"}),
      (s)-[:OBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE s.predicate IN ["CAUSES", "INCREASES"]
OPTIONAL MATCH (t:Statement)-[:SUBJECT]->(c), (t)-[:OBJECT]->(d:Concept), (t)-[:EVIDENCE]->(h:Segment)
WHERE t.predicate IN ["CAUSES", "INCREASES"]
RETURN c, d, g, h

// Q21 start: concept:metabolische Azidose
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "metabolische Azidose"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN o, g

// Q22 start: concept:Laktat
MATCH (s:Statement {predicate: "CAUSES"})-[:SUBJECT]->(:Concept {name: "Laktat"}),
      (s)-[:OBJECT]->(:Concept {name: "metabolische Azidose"}),
      (s)-[:CONDITION]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN c, g

// Q23 not answerable: v2 has no predicate for the purpose of a measure prepared in advance; logged as no_predicate on slide 6.5

// Q24 start: concept:Schwangerschaft
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Schwangerschaft"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[:CONDITION]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN c, g

// Q25 start: concept:Ketonkörpermessung
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[:CONDITION]->(:Concept {name: "Schwangerschaft"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE r.operator = "=" AND toLower(r.value) = "positiv"
RETURN o, g

// Q26 start: concept:Typ2-Diabetes
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Typ2-Diabetes"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[n:CONDITION]->(:Concept {name: "SGLT2-Inhibitor"}),
      (s)-[r:CONDITION]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE n.negated = true AND c.name <> "SGLT2-Inhibitor"
RETURN r, c, g

// Q27 not answerable: the evaluation by colour comparison is a property of the measurement without a second concept; logged as not_a_relation on slide 4.1

// Q28 start: concept:Ketose
MATCH (s:Statement {predicate: "INDICATES"})-[:OBJECT]->(:Concept {name: "Ketose"}),
      (s)-[:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN c, g

// Q29 start: concept:Acetyl-CoA
MATCH (s:Statement)-[:OBJECT]->(:Concept {name: "Acetyl-CoA"}),
      (s)-[:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE s.predicate IN ["PRODUCES", "CONVERTED_TO"]
RETURN c, g

// Q30 start: concept:Ketonkörper
MATCH (s:Statement {predicate: "USED_IN"})-[:SUBJECT]->(:Concept {name: "Ketonkörper"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN o, g

// Q31 start: concept:Blutzucker
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "Blutzucker"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketose"}),
      (s)-[:CONDITION]->(:Concept {name: "SGLT2-Inhibitor"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, g

// Q32 start: concept:Ketose
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Ketose"}),
      (s)-[:CONDITION]->(:Concept {name: "SGLT2-Inhibitor"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN o, g

// Q33 start: concept:Ketonkörper
MATCH (s:Statement {predicate: "CAUSES"})-[:OBJECT]->(k:Concept),
      (s)-[:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE k.name IN ["Ketonkörper", "Ketose"]
RETURN c, g

// Q34 not answerable: the first steps (schwere Erkrankung raises the Insulinbedarf, which equals a relative Insulinmangel) are logged on slide 1.2 as signature (Insulinbedarf is no allowed type) and no_predicate ('entspricht')

// Q35 start: concept:Insulinmangel
MATCH (s:Statement {predicate: "CAUSES"})-[:OBJECT]->(:Concept {name: "Insulinmangel"}),
      (s)-[:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN c, g

// Q36 not answerable: v2 stores value constraints only on SUBJECT and CONDITION edges; the range 300-500 mg/dl of the Blutzucker raised by Insulinmangel is not stored (docs/graph/v2.md#limits-and-open-points)

// Q37 not answerable: v2 has no predicate for the preference of one test over another; logged as no_predicate on slide 3.1

// Q38 start: concept:ß-Hydroxybutyrat
MATCH (s:Statement)-[r:SUBJECT|OBJECT]->(:Concept {name: "ß-Hydroxybutyrat"}),
      (s)-[:OBJECT|CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:EVIDENCE]->(g:Segment)
OPTIONAL MATCH (s)-[:SUBJECT|OBJECT|CONDITION]->(c:Concept)
WHERE NOT c.name IN ["ß-Hydroxybutyrat", "Serum"]
RETURN r, c, g

// Q39 start: concept:Acetoacetat
MATCH (s:Statement)-[r:SUBJECT|OBJECT]->(:Concept {name: "Acetoacetat"}),
      (s)-[:OBJECT|CONDITION]->(:Concept {name: "Urin"}),
      (s)-[:EVIDENCE]->(g:Segment)
OPTIONAL MATCH (s)-[:SUBJECT|OBJECT|CONDITION]->(c:Concept)
WHERE NOT c.name IN ["Acetoacetat", "Urin"]
RETURN r, c, g

// Q40 start: concept:Acetoacetat
MATCH (m:Statement {predicate: "MEASURES"})-[:OBJECT]->(:Concept {name: "Acetoacetat"}),
      (m)-[:CONDITION]->(:Concept {name: "Urin"}),
      (m)-[:SUBJECT]->(test:Concept)
MATCH (s:Statement {predicate: "INTERFERES_WITH"})-[:OBJECT]->(test),
      (s)-[r:SUBJECT]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE toLower(r.qualifier) CONTAINS "falsch negativ"
RETURN c, g

// Q41 start: concept:Ketonkörper
MATCH (:Concept {name: "Ketonkörper"})<-[:OBJECT]-(:Statement {predicate: "IS_A"})-[:SUBJECT]->(m:Concept)
MATCH (s:Statement {predicate: "CONVERTED_TO"})-[:SUBJECT]->(m),
      (s)-[:OBJECT]->(p:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
// Second step: what the product is turned into or consumed by.
OPTIONAL MATCH (t:Statement)-[:SUBJECT|OBJECT]->(p)
WHERE (t.predicate = "CONVERTED_TO" AND EXISTS { (t)-[:SUBJECT]->(p) })
   OR (t.predicate = "CONSUMES" AND EXISTS { (t)-[:OBJECT]->(p) })
OPTIONAL MATCH (t)-[:SUBJECT|OBJECT]->(x:Concept) WHERE x <> p
OPTIONAL MATCH (t)-[:EVIDENCE]->(h:Segment)
RETURN m, p, x, g, h

// Q42 not answerable: v2 has no predicate for the relation between the courses of two values over time; logged as no_predicate on slide 2.3

// Q43 start: concept:Ketonkörper
MATCH (s:Statement {predicate: "REQUIRES"})-[:SUBJECT]->(k:Concept),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE k.name IN ["Ketonkörper", "Abbau von Ketonkörpern"]
   OR EXISTS { (k)<-[:SUBJECT]-(:Statement {predicate: "IS_A"})-[:OBJECT]->(:Concept {name: "Ketonkörper"}) }
RETURN o, g

// Q44 start: concept:Ketonkörper
MATCH (s:Statement {predicate: "EXCRETED_VIA"})-[:SUBJECT]->(k:Concept),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE k.name = "Ketonkörper"
   OR EXISTS { (k)<-[:SUBJECT]-(:Statement {predicate: "IS_A"})-[:OBJECT]->(:Concept {name: "Ketonkörper"}) }
RETURN k, o, g

// N01 start: concept:Glukagon
MATCH (s:Statement)-[:SUBJECT|CONDITION]->(:Concept {name: "Glukagon"}),
      (s)-[:OBJECT]->(p:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
OPTIONAL MATCH (t:Statement)-[:SUBJECT|OBJECT]->(p)
WHERE (t.predicate = "CONVERTED_TO" AND EXISTS { (t)-[:SUBJECT]->(p) })
   OR (t.predicate = "IS_A" AND EXISTS { (t)-[:OBJECT]->(p) })
OPTIONAL MATCH (t)-[:SUBJECT|OBJECT]->(x:Concept) WHERE x <> p
OPTIONAL MATCH (t)-[:EVIDENCE]->(h:Segment)
RETURN p, g, x, h

// N02 start: concept:Acetoacetat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "Acetoacetat"}),
      (s)-[:CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE o.name IN ["Normalbefund", "Normalbereich"]
RETURN r, g

// N03 start: concept:ß-Hydroxybutyrat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "ß-Hydroxybutyrat"}),
      (s)-[:CONDITION]->(:Concept {name: "Serum"}),
      (s)-[:OBJECT]->(:Concept {name: "mittlere Entgleisung"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, g

// N04 not answerable: v2 has no predicate for the composition of a substance, as for its twin Q18; the derivation from Essigsäure is logged as no_predicate on slide 2.1

// N05 start: concept:accelerated starvation
MATCH (s:Statement)-[:OBJECT]->(:Concept {name: "accelerated starvation"}),
      (s)-[:SUBJECT]->(a:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE s.predicate IN ["CAUSES", "CONVERTED_TO", "PRODUCES", "INCREASES"]
OPTIONAL MATCH (s)-[:CONDITION]->(c:Concept)
OPTIONAL MATCH (d:Statement {predicate: "DECREASES"})-[:OBJECT]->(c),
               (d)-[:SUBJECT]->(b:Concept),
               (d)-[:EVIDENCE]->(h:Segment)
RETURN a, c, b, g, h

// N06 start: concept:SGLT2-Inhibitor
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "euglykämische Ketoazidose"}),
      (s)-[:CONDITION]->(:Concept {name: "SGLT2-Inhibitor"}),
      (s)-[:OBJECT]->(o:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN o, g

// N07 start: concept:Ketonkörper
MATCH (s:Statement)-[:SUBJECT]->(:Concept {name: "Ketonkörper"}),
      (s)-[:CONDITION]->(:Concept {name: "Schwangerschaft"}),
      (s)-[:OBJECT]->(f:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE s.predicate IN ["CAUSES", "INCREASES", "DECREASES"]
MATCH (t:Statement)-[:SUBJECT]->(f), (t)-[:OBJECT]->(o:Concept), (t)-[:EVIDENCE]->(h:Segment)
RETURN f, o, g, h

// N08 start: concept:Typ1-Diabetes
MATCH (s:Statement {predicate: "INDICATION_FOR"})-[:SUBJECT]->(:Concept {name: "Typ1-Diabetes"}),
      (s)-[:OBJECT]->(:Concept {name: "Ketonkörpermessung"}),
      (s)-[r:CONDITION]->(c:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
// How often is a timing of the statement.
WHERE s.timing IS NOT NULL
RETURN r, c, g

// N09 start: concept:Laktat
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "Laktat"}),
      (s)-[:OBJECT]->(:Concept {name: "metabolische Azidose"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, g

// N10 start: concept:Ketonkörper
MATCH (:Concept {name: "Ketonkörper"})<-[:OBJECT]-(:Statement {predicate: "IS_A"})-[:SUBJECT]->(m:Concept)
MATCH (s:Statement {predicate: "CONVERTED_TO"})-[:SUBJECT]->(m),
      (s)-[r:SUBJECT|OBJECT|CONDITION]->(:Concept),
      (s)-[:EVIDENCE]->(g:Segment)
WHERE r.duration IS NOT NULL
RETURN r, g

// N11 start: concept:Aceton
MATCH (s:Statement {predicate: "INDICATES"})-[r:SUBJECT]->(:Concept {name: "Aceton"}),
      (s)-[:CONDITION]->(:Concept {name: "Ausatemluft"}),
      (s)-[:EVIDENCE]->(g:Segment)
RETURN r, g
