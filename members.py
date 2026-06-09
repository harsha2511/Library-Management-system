from database import get_connection


def add_member(name, email, phone=None):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO members (name, email, phone) VALUES (?,?,?)",
            (name, email, phone),
        )
    print(f"  Member '{name}' registered successfully.")


def list_members(active_only=False):
    with get_connection() as conn:
        if active_only:
            rows = conn.execute(
                "SELECT * FROM members WHERE is_active=1 ORDER BY name"
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM members ORDER BY name").fetchall()
    return rows


def search_members(keyword):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM members WHERE name LIKE ? OR email LIKE ?",
            (f"%{keyword}%", f"%{keyword}%"),
        ).fetchall()
    return rows


def get_member(member_id):
    with get_connection() as conn:
        return conn.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()


def update_member(member_id, name=None, email=None, phone=None):
    m = get_member(member_id)
    if not m:
        print("  Member not found.")
        return
    with get_connection() as conn:
        conn.execute(
            "UPDATE members SET name=?, email=?, phone=? WHERE id=?",
            (name or m["name"], email or m["email"], phone or m["phone"], member_id),
        )
    print("  Member updated.")


def deactivate_member(member_id):
    with get_connection() as conn:
        active_loans = conn.execute(
            "SELECT COUNT(*) FROM loans WHERE member_id=? AND returned_date IS NULL",
            (member_id,),
        ).fetchone()[0]
        if active_loans:
            print("  Cannot deactivate — member has unreturned books.")
            return
        conn.execute("UPDATE members SET is_active=0 WHERE id=?", (member_id,))
    print("  Member deactivated.")
