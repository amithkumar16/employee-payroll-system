"""
Employee Payroll System (Python + SQLite + Tkinter)

Single-file application: employee_payroll_system.py

Features:
- Manage employees (Add / Update / Delete / View)
- Calculate payroll for an employee (basic salary + allowances - deductions)
- Save generated payslips into a payrolls table
- View payslips and export a payslip as plain-text

No external dependencies required. Works with Python 3.8+.

Run: python employee_payroll_system.py
"""

import sqlite3
import os
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

DB_FILE = "payroll.db"

# --------------------------- Database Layer ---------------------------

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        emp_code TEXT UNIQUE NOT NULL,
        department TEXT,
        position TEXT,
        basic_salary REAL NOT NULL
    );
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS payrolls (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER NOT NULL,
        period_start TEXT,
        period_end TEXT,
        basic_salary REAL,
        allowances REAL,
        deductions REAL,
        net_pay REAL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(employee_id) REFERENCES employees(id)
    );
    """)

    conn.commit()
    conn.close()


# --------------------------- Business Logic ---------------------------

def add_employee_to_db(name, emp_code, department, position, basic_salary):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO employees(name, emp_code, department, position, basic_salary) VALUES(?,?,?,?,?)",
            (name, emp_code, department, position, basic_salary),
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError as e:
        return False, str(e)
    finally:
        conn.close()


def update_employee_in_db(emp_id, name, emp_code, department, position, basic_salary):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE employees SET name=?, emp_code=?, department=?, position=?, basic_salary=? WHERE id=?",
            (name, emp_code, department, position, basic_salary, emp_id),
        )
        conn.commit()
        return True, None
    except sqlite3.IntegrityError as e:
        return False, str(e)
    finally:
        conn.close()


def delete_employee_from_db(emp_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM employees WHERE id=?", (emp_id,))
    conn.commit()
    conn.close()


def fetch_all_employees():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM employees ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    return rows


def fetch_employee_by_id(emp_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM employees WHERE id=?", (emp_id,))
    row = cur.fetchone()
    conn.close()
    return row


def save_payroll(employee_id, period_start, period_end, basic_salary, allowances, deductions, net_pay):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO payrolls(employee_id, period_start, period_end, basic_salary, allowances, deductions, net_pay) VALUES(?,?,?,?,?,?,?)",
        (employee_id, period_start, period_end, basic_salary, allowances, deductions, net_pay),
    )
    conn.commit()
    conn.close()


def fetch_payrolls_for_employee(emp_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT p.*, e.name, e.emp_code FROM payrolls p JOIN employees e ON p.employee_id=e.id WHERE employee_id=? ORDER BY p.created_at DESC",
        (emp_id,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


# --------------------------- Utility ---------------------------

def calculate_net_pay(basic_salary, allowances, deductions):
    try:
        basic = float(basic_salary)
    except Exception:
        basic = 0.0
    try:
        allw = float(allowances)
    except Exception:
        allw = 0.0
    try:
        ded = float(deductions)
    except Exception:
        ded = 0.0
    net = basic + allw - ded
    return round(net, 2)


# --------------------------- GUI ---------------------------
import matplotlib.pyplot as plt
from collections import defaultdict

class PayrollApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Employee Payroll System")
        self.geometry("980x650")
        self.resizable(False, False)

        # Top Notebook
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.employee_frame = ttk.Frame(self.notebook)
        self.payroll_frame = ttk.Frame(self.notebook)

        self.notebook.add(self.employee_frame, text="Employees")
        self.notebook.add(self.payroll_frame, text="Payroll")

        self.create_employee_tab()
        self.create_payroll_tab()

        # Add Salary Analysis Button
        analysis_btn = ttk.Button(self, text="Salary Analysis Charts", command=self.open_salary_analysis)
        analysis_btn.pack(pady=5)

    # ---------------- Employee Tab ----------------
    def create_employee_tab(self):
        left = ttk.Frame(self.employee_frame, padding=10)
        left.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(left, text="Add / Edit Employee", font=(None, 12, "bold")).pack(anchor=tk.W)

        form = ttk.Frame(left)
        form.pack(pady=6)

        ttk.Label(form, text="Full Name:").grid(row=0, column=0, sticky=tk.W, pady=3)
        self.e_name = ttk.Entry(form, width=30)
        self.e_name.grid(row=0, column=1, pady=3)

        ttk.Label(form, text="Employee Code:").grid(row=1, column=0, sticky=tk.W, pady=3)
        self.e_code = ttk.Entry(form, width=30)
        self.e_code.grid(row=1, column=1, pady=3)

        ttk.Label(form, text="Department:").grid(row=2, column=0, sticky=tk.W, pady=3)
        self.e_dept = ttk.Entry(form, width=30)
        self.e_dept.grid(row=2, column=1, pady=3)

        ttk.Label(form, text="Position:").grid(row=3, column=0, sticky=tk.W, pady=3)
        self.e_pos = ttk.Entry(form, width=30)
        self.e_pos.grid(row=3, column=1, pady=3)

        ttk.Label(form, text="Basic Salary:").grid(row=4, column=0, sticky=tk.W, pady=3)
        self.e_basic = ttk.Entry(form, width=30)
        self.e_basic.grid(row=4, column=1, pady=3)

        btn_frame = ttk.Frame(left)
        btn_frame.pack(pady=8)

        self.add_btn = ttk.Button(btn_frame, text="Add Employee", command=self.add_employee)
        self.add_btn.grid(row=0, column=0, padx=4)

        self.update_btn = ttk.Button(btn_frame, text="Update Selected", command=self.update_employee)
        self.update_btn.grid(row=0, column=1, padx=4)

        self.delete_btn = ttk.Button(btn_frame, text="Delete Selected", command=self.delete_employee)
        self.delete_btn.grid(row=0, column=2, padx=4)

        # Right side - list of employees
        right = ttk.Frame(self.employee_frame, padding=10)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        ttk.Label(right, text="Employees List", font=(None, 12, "bold")).pack(anchor=tk.W)

        columns = ("id", "name", "emp_code", "department", "position", "basic_salary")
        self.tree = ttk.Treeview(right, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col.replace("_", " ").title())
            self.tree.column(col, width=120 if col != "name" else 200, anchor=tk.CENTER)

        self.tree.pack(fill=tk.BOTH, expand=True, pady=6)
        self.tree.bind("<<TreeviewSelect>>", self.on_employee_select)

        self.refresh_employee_list()

    def add_employee(self):
        name = self.e_name.get().strip()
        code = self.e_code.get().strip()
        dept = self.e_dept.get().strip()
        pos = self.e_pos.get().strip()
        basic = self.e_basic.get().strip()

        if not name or not code or not basic:
            messagebox.showerror("Validation", "Name, Employee Code and Basic Salary are required.")
            return

        try:
            basic_val = float(basic)
        except ValueError:
            messagebox.showerror("Validation", "Basic Salary must be a number.")
            return

        ok, err = add_employee_to_db(name, code, dept, pos, basic_val)
        if not ok:
            messagebox.showerror("Error", f"Failed to add employee: {err}")
            return

        messagebox.showinfo("Success", "Employee added.")
        self.clear_employee_form()
        self.refresh_employee_list()

    def update_employee(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Select", "Select an employee from the list to update.")
            return
        item = self.tree.item(sel[0])
        emp_id = item["values"][0]

        name = self.e_name.get().strip()
        code = self.e_code.get().strip()
        dept = self.e_dept.get().strip()
        pos = self.e_pos.get().strip()
        basic = self.e_basic.get().strip()

        if not name or not code or not basic:
            messagebox.showerror("Validation", "Name, Employee Code and Basic Salary are required.")
            return
        try:
            basic_val = float(basic)
        except ValueError:
            messagebox.showerror("Validation", "Basic Salary must be a number.")
            return

        ok, err = update_employee_in_db(emp_id, name, code, dept, pos, basic_val)
        if not ok:
            messagebox.showerror("Error", f"Failed to update: {err}")
            return

        messagebox.showinfo("Success", "Employee updated.")
        self.clear_employee_form()
        self.refresh_employee_list()

    def delete_employee(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Select", "Select an employee from the list to delete.")
            return
        item = self.tree.item(sel[0])
        emp_id = item["values"][0]

        if messagebox.askyesno("Confirm", "Delete the selected employee? This will also remove payrolls for the employee." ):
            delete_employee_from_db(emp_id)
            messagebox.showinfo("Deleted", "Employee deleted.")
            self.refresh_employee_list()

    def on_employee_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item = self.tree.item(sel[0])
        emp = item["values"]
        # id, name, emp_code, department, position, basic_salary
        self.e_name.delete(0, tk.END)
        self.e_name.insert(0, emp[1])
        self.e_code.delete(0, tk.END)
        self.e_code.insert(0, emp[2])
        self.e_dept.delete(0, tk.END)
        self.e_dept.insert(0, emp[3])
        self.e_pos.delete(0, tk.END)
        self.e_pos.insert(0, emp[4])
        self.e_basic.delete(0, tk.END)
        self.e_basic.insert(0, emp[5])

    def clear_employee_form(self):
        self.e_name.delete(0, tk.END)
        self.e_code.delete(0, tk.END)
        self.e_dept.delete(0, tk.END)
        self.e_pos.delete(0, tk.END)
        self.e_basic.delete(0, tk.END)

    def refresh_employee_list(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        rows = fetch_all_employees()
        for row in rows:
            self.tree.insert("", tk.END, values=(row["id"], row["name"], row["emp_code"], row["department"], row["position"], row["basic_salary"]))

    # ---------------- Payroll Tab ----------------
    def create_payroll_tab(self):
        top_frame = ttk.Frame(self.payroll_frame, padding=10)
        top_frame.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(top_frame, text="Select Employee:").grid(row=0, column=0, sticky=tk.W)
        self.employee_combo = ttk.Combobox(top_frame, state="readonly", width=40)
        self.employee_combo.grid(row=0, column=1, padx=6)

        ttk.Label(top_frame, text="Period Start (YYYY-MM-DD):").grid(row=1, column=0, sticky=tk.W, pady=4)
        self.period_start = ttk.Entry(top_frame, width=20)
        self.period_start.grid(row=1, column=1, sticky=tk.W, pady=4)

        ttk.Label(top_frame, text="Period End (YYYY-MM-DD):").grid(row=2, column=0, sticky=tk.W, pady=4)
        self.period_end = ttk.Entry(top_frame, width=20)
        self.period_end.grid(row=2, column=1, sticky=tk.W, pady=4)

        ttk.Label(top_frame, text="Basic Salary:").grid(row=0, column=2, sticky=tk.W, padx=10)
        self.p_basic = ttk.Entry(top_frame, width=20)
        self.p_basic.grid(row=0, column=3, padx=6)

        ttk.Label(top_frame, text="Allowances:").grid(row=1, column=2, sticky=tk.W, padx=10)
        self.p_allow = ttk.Entry(top_frame, width=20)
        self.p_allow.grid(row=1, column=3, padx=6)

        ttk.Label(top_frame, text="Deductions:").grid(row=2, column=2, sticky=tk.W, padx=10)
        self.p_deduct = ttk.Entry(top_frame, width=20)
        self.p_deduct.grid(row=2, column=3, padx=6)

        btn_frame = ttk.Frame(self.payroll_frame, padding=10)
        btn_frame.pack(fill=tk.X)

        ttk.Button(btn_frame, text="Load Employees", command=self.load_employees_into_combo).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_frame, text="Auto-Fill Basic from Employee", command=self.autofill_basic).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_frame, text="Calculate Net Pay", command=self.on_calculate).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_frame, text="Save Payslip", command=self.on_save_payslip).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_frame, text="View Payslips", command=self.open_payslips_window).pack(side=tk.LEFT, padx=6)

        # Net pay label
        self.net_label = ttk.Label(self.payroll_frame, text="Net Pay: 0.00", font=(None, 12, "bold"))
        self.net_label.pack(anchor=tk.W, padx=14, pady=6)

        self.load_employees_into_combo()

    def load_employees_into_combo(self):
        rows = fetch_all_employees()
        display = [f"{r['id']} - {r['name']} ({r['emp_code']})" for r in rows]
        self.employee_combo['values'] = display
        if display:
            self.employee_combo.current(0)

    def autofill_basic(self):
        sel = self.employee_combo.get()
        if not sel:
            messagebox.showerror("Select", "Choose an employee first.")
            return
        emp_id = int(sel.split("-")[0].strip())
        emp = fetch_employee_by_id(emp_id)
        if emp:
            self.p_basic.delete(0, tk.END)
            self.p_basic.insert(0, str(emp['basic_salary']))
        else:
            messagebox.showerror("Error", "Employee not found.")

    def on_calculate(self):
        basic = self.p_basic.get().strip() or "0"
        allowances = self.p_allow.get().strip() or "0"
        deductions = self.p_deduct.get().strip() or "0"
        net = calculate_net_pay(basic, allowances, deductions)
        self.net_label.config(text=f"Net Pay: {net:.2f}")
        return net

    def on_save_payslip(self):
        sel = self.employee_combo.get()
        if not sel:
            messagebox.showerror("Select", "Choose an employee first.")
            return
        emp_id = int(sel.split("-")[0].strip())
        period_start = self.period_start.get().strip()
        period_end = self.period_end.get().strip()
        basic = self.p_basic.get().strip() or "0"
        allowances = self.p_allow.get().strip() or "0"
        deductions = self.p_deduct.get().strip() or "0"

        # Basic validation for dates (simple)
        if not period_start or not period_end:
            messagebox.showerror("Validation", "Enter period start and end dates.")
            return

        try:
            # tries to parse dates
            datetime.datetime.strptime(period_start, "%Y-%m-%d")
            datetime.datetime.strptime(period_end, "%Y-%m-%d")
        except ValueError:
            messagebox.showerror("Validation", "Dates must be in YYYY-MM-DD format.")
            return

        net = self.on_calculate()
        save_payroll(emp_id, period_start, period_end, float(basic), float(allowances), float(deductions), net)
        messagebox.showinfo("Saved", "Payslip saved to the database.")

    def open_payslips_window(self):
        sel = self.employee_combo.get()
        if not sel:
            messagebox.showerror("Select", "Choose an employee first to view payslips.")
            return
        emp_id = int(sel.split("-")[0].strip())
        rows = fetch_payrolls_for_employee(emp_id)

        win = tk.Toplevel(self)
        win.title("Payslips")
        win.geometry("850x450")

        cols = ("id", "period_start", "period_end", "basic_salary", "allowances", "deductions", "net_pay", "created_at")
        tree = ttk.Treeview(win, columns=cols, show='headings')
        for c in cols:
            tree.heading(c, text=c.replace("_", " ").title())
            tree.column(c, width=110, anchor=tk.CENTER)
        tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

        for r in rows:
            tree.insert("", tk.END, values=(r['id'], r['period_start'], r['period_end'], r['basic_salary'], r['allowances'], r['deductions'], r['net_pay'], r['created_at']))

        btn_frame = ttk.Frame(win)
        btn_frame.pack(fill=tk.X, padx=8, pady=6)

        def on_view():
            sel_item = tree.selection()
            if not sel_item:
                messagebox.showerror("Select", "Select a payslip to view.")
                return
            item = tree.item(sel_item[0])
            vals = item['values']
            payslip_text = self.format_payslip_text(emp_id, vals)
            self.show_payslip_text(payslip_text)

        def on_export():
            sel_item = tree.selection()
            if not sel_item:
                messagebox.showerror("Select", "Select a payslip to export.")
                return
            item = tree.item(sel_item[0])
            vals = item['values']
            payslip_text = self.format_payslip_text(emp_id, vals)
            path = filedialog.asksaveasfilename(defaultextension='.txt', filetypes=[('Text files','*.txt')])
            if path:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(payslip_text)
                messagebox.showinfo('Exported', f'Payslip exported to: {path}')

        ttk.Button(btn_frame, text="View Selected Payslip", command=on_view).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_frame, text="Export Selected Payslip", command=on_export).pack(side=tk.LEFT, padx=6)

    def format_payslip_text(self, emp_id, payroll_row_values):
        emp = fetch_employee_by_id(emp_id)
        # payroll_row_values format: id, period_start, period_end, basic, allowances, deductions, net_pay, created_at
        pid, start, end, basic, allowances, deductions, net_pay, created_at = payroll_row_values

        # Convert strings to float for formatting
        basic = float(basic)
        allowances = float(allowances)
        deductions = float(deductions)
        net_pay = float(net_pay)

        lines = []
        lines.append("PAYSLIP")
        lines.append("----------------------------------------")
        lines.append(f"Employee: {emp['name']} ({emp['emp_code']})")
        lines.append(f"Department: {emp['department']} | Position: {emp['position']}")
        lines.append(f"Period: {start} to {end}")
        lines.append("")
        lines.append(f"Basic Salary: {basic:.2f}")
        lines.append(f"Allowances: {allowances:.2f}")
        lines.append(f"Deductions: {deductions:.2f}")
        lines.append(f"NET PAY: {net_pay:.2f}")
        lines.append("")
        lines.append(f"Generated on: {created_at}")
        return "\n".join(lines)


    def show_payslip_text(self, text):
        win = tk.Toplevel(self)
        win.title("Payslip Preview")
        txt = tk.Text(win, wrap=tk.WORD, width=80, height=20)
        txt.insert(tk.END, text)
        txt.config(state=tk.DISABLED)
        txt.pack(padx=8, pady=8)


    # ---------------- Salary Analysis ----------------
    def open_salary_analysis(self):
        rows = fetch_all_employees()
        if not rows:
            messagebox.showerror("No Data", "No employees found to analyze.")
            return

        # Prepare data
        dept_salary = defaultdict(float)
        salary_list = []
        names = []

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT name, basic_salary, department FROM employees")
        data = cur.fetchall()
        conn.close()

        for d in data:
            names.append(d["name"])
            salary_list.append(d["basic_salary"])
            dept_salary[d["department"]] += d["basic_salary"]

        # Chart 1: Salary Comparison (Bar Chart)
        plt.figure(figsize=(10,5))
        plt.bar(names, salary_list)
        plt.title("Employee Salary Comparison")
        plt.xlabel("Employees")
        plt.ylabel("Basic Salary")
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        plt.show()

        # Chart 2: Department Salary Distribution (Pie Chart)
        plt.figure(figsize=(8,6))
        plt.pie(dept_salary.values(), labels=dept_salary.keys(), autopct='%1.1f%%')
        plt.title("Salary Distribution by Department")
        plt.show()

# --------------------------- Entry point ---------------------------

if __name__ == "__main__":
    # initialize database if not exists
    init_db()

    app = PayrollApp()
    app.mainloop()
