# 12. CAP files are always drafts

**Decision.** Every CAP 1.2 file has `<status>Draft</status>` and says in its text that it is not an
official warning. There is no setting to change this.

**Why.** Systems that receive CAP may forward `Actual` messages to phones and sirens without a person in
between. A screening estimate must never travel that way. An agency that wants to use the file can check
it and issue its own message.
