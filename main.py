from database import init_db
import books as bk
import members as mb
import loans as ln
import reports as rp


# ─── helpers ────────────────────────────────────────────────────────────────

def _input(prompt):
    return input(prompt).strip()


def _int(prompt):
    while True:
        try:
            return int(_input(prompt))
        except ValueError:
            print("  Please enter a valid number.")


def _print_books(rows):
    if not rows:
        print("  No books found.")
        return
    print(f"\n  {'ID':<4} {'Title':<35} {'Author':<25} {'Genre':<15} {'Avail/Total'}")
    print("  " + "-" * 90)
    for r in rows:
        print(f"  {r['id']:<4} {r['title']:<35} {r['author']:<25} {str(r['genre'] or ''):<15} {r['available']}/{r['total_copies']}")


def _print_members(rows):
    if not rows:
        print("  No members found.")
        return
    print(f"\n  {'ID':<4} {'Name':<25} {'Email':<30} {'Phone':<15} {'Joined'}")
    print("  " + "-" * 90)
    for r in rows:
        print(f"  {r['id']:<4} {r['name']:<25} {r['email']:<30} {str(r['phone'] or ''):<15} {r['joined_date']}")


def _print_loans(rows, active=True):
    if not rows:
        print("  No loans found.")
        return
    if active:
        print(f"\n  {'ID':<4} {'Book':<35} {'Member':<20} {'Issued':<12} {'Due':<12} {'Status'}")
        print("  " + "-" * 95)
        for r in rows:
            print(f"  {r['id']:<4} {r['title']:<35} {r['name']:<20} {r['issued_date']:<12} {r['due_date']:<12} {r['status']}")
    else:
        print(f"\n  {'ID':<4} {'Book':<30} {'Member':<20} {'Issued':<12} {'Due':<12} {'Returned':<12} {'Fine'}")
        print("  " + "-" * 100)
        for r in rows:
            ret = r['returned_date'] or "—"
            fine = f"Rs {r['fine']:.0f}" if r['fine'] else "—"
            print(f"  {r['id']:<4} {r['title']:<30} {r['name']:<20} {r['issued_date']:<12} {r['due_date']:<12} {ret:<12} {fine}")


# ─── menus ───────────────────────────────────────────────────────────────────

def books_menu():
    while True:
        print("""
  ── Books ──────────────────────────
  1. Add book
  2. List all books
  3. List available books
  4. Search books
  5. Update book
  6. Delete book
  0. Back
""")
        ch = _input("  Choice: ")
        if ch == "1":
            t = _input("  Title  : ")
            a = _input("  Author : ")
            i = _input("  ISBN   : ")
            g = _input("  Genre  : ")
            c = _int  ("  Copies : ")
            bk.add_book(t, a, i or None, g or None, c)
        elif ch == "2":
            _print_books(bk.list_books())
        elif ch == "3":
            _print_books(bk.list_books(available_only=True))
        elif ch == "4":
            kw = _input("  Keyword: ")
            _print_books(bk.search_books(kw))
        elif ch == "5":
            bid = _int("  Book ID : ")
            print("  (Leave blank to keep current value)")
            t = _input("  Title   : ") or None
            a = _input("  Author  : ") or None
            i = _input("  ISBN    : ") or None
            g = _input("  Genre   : ") or None
            c = _input("  Copies  : ")
            bk.update_book(bid, t, a, i, g, int(c) if c else None)
        elif ch == "6":
            bid = _int("  Book ID: ")
            bk.delete_book(bid)
        elif ch == "0":
            break
        else:
            print("  Invalid choice.")


def members_menu():
    while True:
        print("""
  ── Members ────────────────────────
  1. Register member
  2. List all members
  3. Search members
  4. Update member
  5. Deactivate member
  0. Back
""")
        ch = _input("  Choice: ")
        if ch == "1":
            n = _input("  Name  : ")
            e = _input("  Email : ")
            p = _input("  Phone : ")
            mb.add_member(n, e, p or None)
        elif ch == "2":
            _print_members(mb.list_members())
        elif ch == "3":
            kw = _input("  Keyword: ")
            _print_members(mb.search_members(kw))
        elif ch == "4":
            mid = _int("  Member ID : ")
            print("  (Leave blank to keep current value)")
            n = _input("  Name  : ") or None
            e = _input("  Email : ") or None
            p = _input("  Phone : ") or None
            mb.update_member(mid, n, e, p)
        elif ch == "5":
            mid = _int("  Member ID: ")
            mb.deactivate_member(mid)
        elif ch == "0":
            break
        else:
            print("  Invalid choice.")


def loans_menu():
    while True:
        print("""
  ── Loans ──────────────────────────
  1. Issue book
  2. Return book
  3. Active loans
  4. Overdue loans
  5. Loan history (by member)
  6. Loan history (by book)
  0. Back
""")
        ch = _input("  Choice: ")
        if ch == "1":
            bid = _int("  Book ID  : ")
            mid = _int("  Member ID: ")
            ln.issue_book(bid, mid)
        elif ch == "2":
            lid = _int("  Loan ID: ")
            ln.return_book(lid)
        elif ch == "3":
            _print_loans(ln.list_active_loans(), active=True)
        elif ch == "4":
            rows = ln.overdue_loans()
            if not rows:
                print("  No overdue loans.")
            else:
                print(f"\n  {'ID':<4} {'Book':<30} {'Member':<20} {'Email':<28} {'Due':<12} {'Days OD':<9} {'Est. Fine'}")
                print("  " + "-" * 110)
                for r in rows:
                    print(f"  {r['id']:<4} {r['title']:<30} {r['name']:<20} {r['email']:<28} {r['due_date']:<12} {int(r['days_overdue']):<9} Rs {r['estimated_fine']:.0f}")
        elif ch == "5":
            mid = _int("  Member ID: ")
            _print_loans(ln.loan_history(member_id=mid), active=False)
        elif ch == "6":
            bid = _int("  Book ID: ")
            _print_loans(ln.loan_history(book_id=bid), active=False)
        elif ch == "0":
            break
        else:
            print("  Invalid choice.")


def reports_menu():
    while True:
        print("""
  ── Reports ────────────────────────
  1. Library summary
  2. Top borrowed books
  3. Top active members
  0. Back
""")
        ch = _input("  Choice: ")
        if ch == "1":
            rp.summary()
        elif ch == "2":
            rows = rp.top_books()
            print(f"\n  {'Title':<35} {'Author':<25} {'Times Borrowed'}")
            print("  " + "-" * 70)
            for r in rows:
                print(f"  {r['title']:<35} {r['author']:<25} {r['times_borrowed']}")
        elif ch == "3":
            rows = rp.top_members()
            print(f"\n  {'Name':<25} {'Email':<30} {'Books Borrowed'}")
            print("  " + "-" * 70)
            for r in rows:
                print(f"  {r['name']:<25} {r['email']:<30} {r['books_borrowed']}")
        elif ch == "0":
            break
        else:
            print("  Invalid choice.")


# ─── main ────────────────────────────────────────────────────────────────────

def main():
    init_db()
    print("\n  ╔══════════════════════════════════╗")
    print("  ║   LIBRARY MANAGEMENT SYSTEM     ║")
    print("  ╚══════════════════════════════════╝")
    while True:
        print("""
  ── Main Menu ──────────────────────
  1. Books
  2. Members
  3. Loans
  4. Reports
  0. Exit
""")
        ch = _input("  Choice: ")
        if ch == "1":
            books_menu()
        elif ch == "2":
            members_menu()
        elif ch == "3":
            loans_menu()
        elif ch == "4":
            reports_menu()
        elif ch == "0":
            print("\n  Goodbye!\n")
            break
        else:
            print("  Invalid choice.")


if __name__ == "__main__":
    main()
