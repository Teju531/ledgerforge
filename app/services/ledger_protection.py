'''THIS FILE IS USED FOR PROTECTING POSTED JOURNAL ENTRIES AND LINES IN THE ACCOUNTING SYSTEM.
IT ENSURES THAT ONCE A JOURNAL ENTRY IS MARKED AS POSTED, IT CANNOT BE MODIFIED OR DELETED, AND ANY ATTEMPT TO DO SO WILL RAISE'''
from sqlalchemy import event, inspect
from sqlalchemy.orm import Session

from app.models.journal_entry import JournalEntry
from app.models.journal_line import JournalLine


@event.listens_for(Session, "before_flush")
def protect_posted_ledger(session, flush_context, instances):
    for obj in session.dirty:
        if isinstance(obj, JournalEntry):
            state = inspect(obj)
            if state.persistent and state.attrs.description.history.has_changes():
                old_status = state.attrs.status.loaded_value
                if old_status == "POSTED":
                    raise ValueError(
                        "Posted journal entries are read-only. "
                        "Create a reversing entry to correct an error."
                    )

        elif isinstance(obj, JournalLine):
            entry = session.get(JournalEntry, obj.entry_id)
            if entry is not None and entry.status == "POSTED":
                raise ValueError(
                    "Lines belonging to posted journal entries are read-only. "
                    "Create a reversing entry to correct an error."
                )

    for obj in session.deleted:
        if isinstance(obj, JournalEntry) and obj.status == "POSTED":
            raise ValueError(
                "Posted journal entries cannot be deleted. "
                "Create a reversing entry to correct an error."
            )

        if isinstance(obj, JournalLine):
            entry = session.get(JournalEntry, obj.entry_id)
            if entry is not None and entry.status == "POSTED":
                raise ValueError(
                    "Lines belonging to posted journal entries cannot be deleted. "
                    "Create a reversing entry to correct an error."
                )
