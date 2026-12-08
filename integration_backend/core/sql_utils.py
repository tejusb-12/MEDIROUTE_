from typing import Any, Callable, Dict, Optional

from fastapi import HTTPException, status


def extract_updates(
    payload: Any,
    fields: Dict[str, Optional[Callable[[Any], Any]]],
) -> Dict[str, Any]:
    updates: Dict[str, Any] = {}
    for name, transform in fields.items():
        val = getattr(payload, name, None)
        if val is None:
            continue
        if isinstance(val, str) and not val and transform is not None:
            continue
        updates[name] = transform(val) if transform else val
    return updates


def apply_partial_update(
    db: Any,
    table: str,
    pk_col: str,
    pk_val: str,
    updates: Dict[str, Any],
    not_found_label: str,
) -> Dict[str, Any]:
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields provided to update.")

    cols = ", ".join(f"`{col}` = %s" for col in updates)
    params = list(updates.values()) + [pk_val]
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(f"UPDATE `{table}` SET {cols} WHERE `{pk_col}` = %s", params)
            if cur.rowcount == 0:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{not_found_label} not found.")
            cur.execute(f"SELECT * FROM `{table}` WHERE `{pk_col}` = %s", (pk_val,))
            return cur.fetchone()
