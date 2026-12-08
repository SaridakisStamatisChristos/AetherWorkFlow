# Observed scoped CI evidence

Ubuntu hosted Python 3.12; build wheel, install wheel, pip check, hash, resolved inventory, doctor, pytest. Not the native F5 matrix or a proof of all acceptance clauses.

| Package | Tested commit | Run | Tests | Wheel SHA-256 |
|---|---|---|---:|---|
| A1 | 5bf85009922ca4bfa93ef5b0bd98ea34b757d4f1 | 48123264773 | 3 | 0034fdc7c4617633a2fe38c269527fdd1344140ba243d6a622fac6202082f64b |
| A2 | b325fcbafd04a92c5232d67126b3bf4dcbac6aa1 | 48123471095 | 14 | 0c139c1da8a59a451ad1d38ee5545326b87c332aeeaebbb2f25c7a871f3dc01b |
| A3 | d851c8c9228b207f31e9524eef21dbed3e97809b | 48123689541 | 18 | 6c3293065622c760819b35d69430ae462854a3ef471a5429140d8b44c59cfa3b |
| A4 | 88c67b6c0dc50fd6d46aa7a2a6153ecfe7630d2b | 48123973563 | 21 | d25e4e0d7989bd543371858e1a9a68e83d2f777090502bc4f31a9b3c26f623fe |
| A5 | 9db011847d34dd7c9a4069ba59022284e328983a | 48124307660 | 23 | 1cf8ae1f77df77cf5dcfff4f381fc27706909c8b947705e76affa94e5d27ce12 |

Hashes and counts observed in actual job logs, wheel bytes not independently downloaded. Source specification exact Git blob identity verified separately.
