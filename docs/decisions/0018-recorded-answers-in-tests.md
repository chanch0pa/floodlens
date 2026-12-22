# 18. Tests use recorded answers of the real services

**Decision.** Tests never use the network. Integration tests and the smoke test read recorded answers of
all sources for a small area at Petropavl, 3.8 MB in `tests/fixtures/cache`.

**Why.** Invented answers would only prove that the code agrees with our idea of a service. Recorded ones
contain the surprises: missing values, odd tags, river names in twenty languages. And the free services
are not loaded by every push.

**How.** `FLOODLENS_OFFLINE=1` forbids the network and accepts old cache files, `FLOODLENS_TODAY` fixes
the date. Formulas are tested separately, on valleys with a known answer.
