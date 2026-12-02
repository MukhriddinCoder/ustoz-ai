from __future__ import annotations

from pathlib import Path

from aiogram.fsm.context import FSMContext

from .services.media import remove_tree


async def discard_flow_files(state: FSMContext) -> None:
    """FSM ma'lumotlaridagi vaqtinchalik rasm va ish papkalarini o'chiradi."""
    try:
        data = await state.get_data()
    except Exception:
        return

    for item in data.get("images") or []:
        try:
            Path(item).unlink(missing_ok=True)
        except (OSError, TypeError, ValueError):
            pass

    job_dir = data.get("job_dir")
    if job_dir:
        try:
            remove_tree(Path(job_dir))
        except (OSError, TypeError, ValueError):
            pass
