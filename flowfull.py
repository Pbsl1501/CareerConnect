import tkinter as tk
from tkinter import messagebox, ttk, filedialog
import re
import random
import functools
import logging
import uuid
import csv
from abc import ABC, abstractmethod

# =====================================================================
# GLOBAL CONFIGURATION & DECORATORS
# =====================================================================
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - [%(funcName)s] - %(message)s')


def audit_log_event(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logging.info(f"System Routine Initiated: '{func.__name__}'")
        result = func(*args, **kwargs)
        logging.info(f"System Routine Concluded: '{func.__name__}'")
        return result

    return wrapper


# =====================================================================
# CUSTOM EXCEPTIONS
# =====================================================================
class JobPortalException(Exception): pass


class DuplicateApplicationException(JobPortalException): pass


class InterviewConflictException(JobPortalException): pass


class JobEngineException(JobPortalException): pass


# =====================================================================
# CORE OOP MODEL LAYER (ABSTRACTION & INHERITANCE)
# =====================================================================
class Person(ABC):
    def __init__(self, user_id, name, email, password, role):
        self._user_id = user_id
        self._name = name
        self._email = email
        self._password = password
        self._role = role

    @abstractmethod
    def get_details(self):
        pass

    def verify_credentials(self, input_email, input_password):
        return self._email == input_email and self._password == input_password


class JobSeeker(Person):
    def __init__(self, user_id, name, email, password):
        super().__init__(user_id, name, email, password, "JobSeeker")
        self.skills = set()
        self.experience_years = 0
        self.applied_jobs = []  # List of Job IDs

    def get_details(self):
        return f"Candidate: {self._name} | Skills: {list(self.skills)} | Exp: {self.experience_years} Yrs"


class Recruiter(Person):
    def __init__(self, user_id, name, email, password, company_name):
        super().__init__(user_id, name, email, password, "Recruiter")
        self.company_name = company_name
        self.posted_jobs = []  # List of Job IDs

    def get_details(self):
        return f"Recruiter: {self._name} @ {self.company_name}"


# =====================================================================
# CENTRALIZED APPLICATION CONTROLLER (COMPOSITION)
# =====================================================================
class JobPortalSystem:
    def __init__(self):
        # Master Data Stores (Simulating Relational Tables)
        self.users = {}  # email -> Person Object
        self.jobs = {}  # job_id -> dict
        self.applications = []  # list of dicts
        self.interviews = []  # list of dicts
        self.transaction_logs = []  # System Audit Logs

        self.seed_mock_data()

    def seed_mock_data(self):
        # Pre-populating records to make the GUI immediately interactive
        self.users["candidate@niet.edu.in"] = JobSeeker("USR-001", "Siddharth Sharma", "candidate@niet.edu.in",
                                                        "pass123")
        self.users["candidate@niet.edu.in"].skills = {"Python", "SQL", "Tkinter"}
        self.users["candidate@niet.edu.in"].experience_years = 3

        self.users["recruiter@hr.com"] = Recruiter("USR-002", "HR Manager", "recruiter@hr.com", "recruiter123",
                                                   "NextGen Labs")

        self.jobs["JOB-101"] = {"title": "Senior Cloud Kernel Architect", "skills": {"Python", "AWS"}, "experience": 5,
                                "salary": 165000.0, "recruiter": "recruiter@hr.com"}
        self.jobs["JOB-102"] = {"title": "Full Stack Developer", "skills": {"React", "Python", "SQL"}, "experience": 2,
                                "salary": 110000.0, "recruiter": "recruiter@hr.com"}

        self.applications.append(
            {"app_id": "APP-901", "candidate": "Siddharth Sharma", "email": "candidate@niet.edu.in",
             "job_id": "JOB-101", "status": "Shortlisted"})
        self.interviews.append(
            {"id": "INT-11", "app_id": "APP-901", "timestamp": "2026-06-20 10:00", "interviewer": "Dr. Ramesh"})

        self.log_transaction("SYSTEM_INIT", "SUCCESS", "kernel_system")

    def log_transaction(self, event, status, actor):
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.transaction_logs.append({"timestamp": timestamp, "event": event, "status": status, "actor": actor})


# =====================================================================
# MASTER GUI FRAMEWORK OUTLINE
# =====================================================================
class MainApplicationContainer(tk.Tk):
    def __init__(self, core_system):
        super().__init__()
        self.backend = core_system
        self.title("CareerConnect - A Job Portal Management System")
        self.geometry("900x650")
        self.configure(bg="#f4f6f9")

        # Build Global UI Structure
        self.build_header_canvas()

        # Navigation Notebook Tabs Container
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Instantiate and Embed App Modules
        self.tab_auth = AuthModule(self.notebook, self.backend)
        self.tab_jobs = JobManagementModule(self.notebook, self.backend)
        self.tab_profile = ProfileModule(self.notebook, self.backend)
        self.tab_apps = ApplicationModule(self.notebook, self.backend)
        self.tab_interviews = InterviewModule(self.notebook, self.backend)
        self.tab_reports = ReportsModule(self.notebook, self.backend)

        self.notebook.add(self.tab_auth, text=" Auth & Access ")
        self.notebook.add(self.tab_jobs, text=" Job Requisitions ")
        self.notebook.add(self.tab_profile, text=" Candidate Profiles ")
        self.notebook.add(self.tab_apps, text=" Track Applications ")
        self.notebook.add(self.tab_interviews, text=" Interview Panel ")
        self.notebook.add(self.tab_reports, text=" System Reports ")

    def build_header_canvas(self):
        header_frame = tk.Frame(self, bg="#8B0000", height=65)
        header_frame.pack(fill=tk.X)

        lbl_title = tk.Label(header_frame, text="CAREERCONNECT - A JOB PORTAL MANAGEMENT SYSTEM", fg="white",
                             bg="#8B0000", font=("Helvetica", 13, "bold"))
        lbl_title.pack(side=tk.LEFT, padx=20, pady=15)


# =====================================================================
# MODULE 5.1: SECURE AUTHENTICATION PIPELINE
# =====================================================================
class AuthModule(tk.Frame):
    def __init__(self, parent, backend):
        super().__init__(parent, bg="white")
        self.backend = backend
        self.email_regex = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
        self.build_ui()

    def build_ui(self):
        form_frame = tk.LabelFrame(self, text=" Identity & Gatekeeper Configuration ", bg="white",
                                   font=("Helvetica", 10, "bold"), padx=20, pady=20)
        form_frame.pack(pady=40, padx=40, fill=tk.BOTH, expand=True)

        tk.Label(form_frame, text="Full Legal Identity Name:", bg="white").grid(row=0, column=0, sticky="w", pady=8)
        self.ent_name = tk.Entry(form_frame, width=30, bd=2, relief=tk.GROOVE)
        self.ent_name.grid(row=0, column=1, pady=8, padx=10)

        tk.Label(form_frame, text="Account Communication Email:", bg="white").grid(row=1, column=0, sticky="w", pady=8)
        self.ent_email = tk.Entry(form_frame, width=30, bd=2, relief=tk.GROOVE)
        self.ent_email.grid(row=1, column=1, pady=8, padx=10)

        tk.Label(form_frame, text="Access Password Token:", bg="white").grid(row=2, column=0, sticky="w", pady=8)
        self.ent_pass = tk.Entry(form_frame, width=30, show="*", bd=2, relief=tk.GROOVE)
        self.ent_pass.grid(row=2, column=1, pady=8, padx=10)

        tk.Label(form_frame, text="System Architecture Role:", bg="white").grid(row=3, column=0, sticky="w", pady=8)
        self.cmb_role = ttk.Combobox(form_frame, values=["JobSeeker", "Recruiter"], state="readonly", width=28)
        self.cmb_role.grid(row=3, column=1, pady=8, padx=10)
        self.cmb_role.current(0)

        btn_frame = tk.Frame(form_frame, bg="white")
        btn_frame.grid(row=4, column=0, columnspan=2, pady=25)

        tk.Button(btn_frame, text="Initialize Secure Sign-Up", command=self.register_action, bg="#006400", fg="white",
                  font=("Helvetica", 10, "bold"), padx=10).pack(side=tk.LEFT, padx=15)
        tk.Button(btn_frame, text="Authenticate Session", command=self.login_action, bg="#1c1c1c", fg="white",
                  font=("Helvetica", 10, "bold"), padx=10).pack(side=tk.RIGHT, padx=15)

    @audit_log_event
    def register_action(self):
        name = self.ent_name.get().strip()
        email = self.ent_email.get().strip()
        password = self.ent_pass.get().strip()
        role = self.cmb_role.get()

        if not name or not email or not password:
            messagebox.showerror("Security Boundary Fault", "All authentication fields must be filled.")
            return
        if not self.email_regex.match(email):
            messagebox.showerror("Validation Engine Error",
                                 "Provided string fails standard RFC regex email validation.")
            return
        if email in self.backend.users:
            messagebox.showerror("Identity Collision", "A record with this primary key identifier already exists.")
            return

        if role == "JobSeeker":
            self.backend.users[email] = JobSeeker(str(uuid.uuid4())[:8], name, email, password)
        else:
            self.backend.users[email] = Recruiter(str(uuid.uuid4())[:8], name, email, password, "Default Corp")

        self.backend.log_transaction("USER_REGISTRATION", "SUCCESS", email)
        messagebox.showinfo("Security Approved", f"Account entity created successfully for {name} as {role}.")
        self.clear_fields()

    def clear_fields(self):
        self.ent_name.delete(0, tk.END)
        self.ent_email.delete(0, tk.END)
        self.ent_pass.delete(0, tk.END)

    @audit_log_event
    def login_action(self):
        email = self.ent_email.get().strip()
        password = self.ent_pass.get().strip()

        if email in self.backend.users and self.backend.users[email].verify_credentials(email, password):
            role = self.backend.users[email]._role
            self.backend.log_transaction("USER_LOGIN", "SUCCESS", email)
            messagebox.showinfo("Session Approved", f"Access granted. Profile Authenticated: {role}")
        else:
            self.backend.log_transaction("USER_LOGIN", "FAIL", email)
            messagebox.showerror("Security Denied", "Invalid credentials.")


# =====================================================================
# MODULE 5.2: JOB REQUISITION CONTROL PANEL
# =====================================================================
class JobManagementModule(tk.Frame):
    def __init__(self, parent, backend):
        super().__init__(parent, bg="#f8f9fa")
        self.backend = backend
        self.build_ui()

    def build_ui(self):
        left_panel = tk.LabelFrame(self, text=" Post New Position Openings ", bg="white",
                                   font=("Helvetica", 10, "bold"), padx=10, pady=10)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        tk.Label(left_panel, text="Requisition Job Title:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.ent_title = tk.Entry(left_panel, width=22, bd=2, relief=tk.GROOVE)
        self.ent_title.grid(row=0, column=1, pady=5)

        tk.Label(left_panel, text="Mandated Skills (csv):", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_skills = tk.Entry(left_panel, width=22, bd=2, relief=tk.GROOVE)
        self.ent_skills.grid(row=1, column=1, pady=5)

        tk.Label(left_panel, text="Min Experience (Yrs):", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_exp = tk.Entry(left_panel, width=22, bd=2, relief=tk.GROOVE)
        self.ent_exp.grid(row=2, column=1, pady=5)

        tk.Label(left_panel, text="Annual Salary ($):", bg="white").grid(row=3, column=0, sticky="w", pady=5)
        self.ent_salary = tk.Entry(left_panel, width=22, bd=2, relief=tk.GROOVE)
        self.ent_salary.grid(row=3, column=1, pady=5)

        tk.Button(left_panel, text="Publish Requisition", command=self.add_job, bg="#00008b", fg="white",
                  font=("Helvetica", 9, "bold"), width=25).grid(row=4, column=0, columnspan=2, pady=10)

        search_frame = tk.LabelFrame(left_panel, text=" Recursive Registry Query Engine ", bg="white")
        search_frame.grid(row=5, column=0, columnspan=2, pady=15, sticky="ew")
        self.ent_query = tk.Entry(search_frame, width=12, bd=2, relief=tk.SUNKEN)
        self.ent_query.pack(side=tk.LEFT, padx=5, pady=5)
        tk.Button(search_frame, text="Scan Core", command=self.search_job, bg="#1c1c1c", fg="white").pack(side=tk.RIGHT,
                                                                                                          padx=5,
                                                                                                          pady=5)

        right_panel = tk.Frame(self, bg="#f8f9fa")
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        tk.Button(right_panel, text="Sort by Salary Hierarchy (Lambda Sort)", command=self.sort_jobs,
                  bg="#e1e1e1").pack(anchor="w", pady=5)

        self.tree = ttk.Treeview(right_panel, columns=("ID", "Title", "Salary", "Exp"), show="headings")
        self.tree.heading("ID", text="Job ID")
        self.tree.heading("Title", text="Position Title")
        self.tree.heading("Salary", text="Compensation")
        self.tree.heading("Exp", text="Required Exp")
        self.tree.column("ID", width=80)
        self.tree.column("Title", width=160)
        self.tree.column("Salary", width=90)
        self.tree.column("Exp", width=90)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.refresh_display(self.backend.jobs)

    def refresh_display(self, data_source):
        for record in self.tree.get_children():
            self.tree.delete(record)
        for jid, meta in data_source.items():
            self.tree.insert("", tk.END,
                             values=(jid, meta["title"], f"${meta['salary']:,.2f}", f"{meta['experience']} Yrs"))

    def add_job(self):
        try:
            title = self.ent_title.get().strip()
            skills = self.ent_skills.get().strip()
            exp = int(self.ent_exp.get().strip())
            salary = float(self.ent_salary.get().strip())

            if not title or not skills:
                raise JobEngineException("Input bounds exception: Blank alphanumeric entries rejected.")

            jid = f"JOB-{random.randint(100, 999)}"
            skill_set = {s.strip() for s in skills.split(",") if s.strip()}

            self.backend.jobs[jid] = {"title": title, "skills": skill_set, "experience": exp, "salary": salary,
                                      "recruiter": "recruiter@hr.com"}
            self.backend.log_transaction("JOB_POST_CREATION", "SUCCESS", "recruiter@hr.com")
            self.refresh_display(self.backend.jobs)
            messagebox.showinfo("Catalog Success", f"Requisition committed: {jid}")
        except (ValueError, JobEngineException) as ex:
            messagebox.showerror("Pipeline Refusal", f"Aborted: {str(ex)}")

    def sort_jobs(self):
        sorted_map = dict(sorted(self.backend.jobs.items(), key=lambda x: x[1]["salary"], reverse=True))
        self.refresh_display(sorted_map)

    def search_job(self):
        q = self.ent_query.get().strip().lower()
        if not q:
            self.refresh_display(self.backend.jobs)
            return

        items = list(self.backend.jobs.items())
        matched = {}

        def recursive_scan(index):
            if index >= len(items):
                return
            jid, data = items[index]
            if q in data["title"].lower() or any(q in s.lower() for s in data["skills"]):
                matched[jid] = data
            recursive_scan(index + 1)

        recursive_scan(0)
        self.refresh_display(matched)


# =====================================================================
# MODULE 5.3: CANDIDATE IDENTITY & COMPETENCY ENGINE (FIXED SYNTAX)
# =====================================================================
class ProfileModule(tk.Frame):
    def __init__(self, parent, backend):
        super().__init__(parent, bg="white")
        self.backend = backend
        self.target_email = "candidate@niet.edu.in"
        self.build_ui()

    def build_ui(self):
        lbl_banner = tk.Label(self, text="CANDIDATE RADAR SKILL CAPTURE MATRIX", bg="#2f4f4f", fg="white",
                              font=("Helvetica", 10, "bold"), pady=6)
        lbl_banner.pack(fill=tk.X)

        self.lbl_vec = tk.Label(self, text="", font=("Courier New", 10, "bold"), fg="#006400", bg="white",
                                wraplength=500, justify="left")
        self.lbl_vec.pack(pady=20)

        add_frame = tk.Frame(self, bg="white")
        add_frame.pack(pady=10)
        tk.Label(add_frame, text="Inject Unique Skill Set Element:", bg="white").pack(side=tk.LEFT, padx=5)
        self.ent_skill = tk.Entry(add_frame, bd=2, relief=tk.GROOVE)
        self.ent_skill.pack(side=tk.LEFT, padx=5)
        tk.Button(add_frame, text="Commit to Set", command=self.add_skill, bg="#4682b4", fg="white").pack(side=tk.LEFT,
                                                                                                          padx=5)

        eval_frame = tk.LabelFrame(self, text=" Vector Alignment Engine Lab ", bg="#fcfcfc", padx=15, pady=15)
        eval_frame.pack(padx=30, pady=20, fill=tk.BOTH, expand=True)

        tk.Label(eval_frame, text="Target Requirements Vector (comma separated values):", bg="#fcfcfc").pack(anchor="w")
        self.ent_reqs = tk.Entry(eval_frame, bd=2, relief=tk.SUNKEN, width=50)
        self.ent_reqs.pack(fill=tk.X, pady=8)
        self.ent_reqs.insert(0, "Python, SQL, Cloud Architecture, AWS")

        tk.Button(eval_frame, text="Run Analytical Compatibility Scoring", command=self.evaluate_alignment,
                  bg="#d2691e", fg="white", font=("Helvetica", 9, "bold")).pack(pady=10)
        self.update_skills_label()

    def update_skills_label(self):
        user_obj = self.backend.users.get(self.target_email)
        if user_obj and isinstance(user_obj, JobSeeker):
            self.lbl_vec.config(text=f"Active Structural Set Elements:\n{list(user_obj.skills)}")

    def add_skill(self):
        sk = self.ent_skill.get().strip()
        user_obj = self.backend.users.get(self.target_email)
        # FIXED: Removed the accidental duplicate 'collector' syntax word here
        if sk and user_obj and isinstance(user_obj, JobSeeker):
            user_obj.skills.add(sk)
            self.update_skills_label()
            self.ent_skill.delete(0, tk.END)

    def evaluate_alignment(self):
        user_obj = self.backend.users.get(self.target_email)
        if not user_obj or not isinstance(user_obj, JobSeeker):
            return

        reqs_list = [r.strip() for r in self.ent_reqs.get().split(",") if r.strip()]
        reqs_set = set(reqs_list)

        score = self.calculate_alignment_score(user_obj.skills, reqs_set)
        messagebox.showinfo("Analytical Matrix Match", f"Profile Compatibility Co-efficient: {score}% Match")

    @staticmethod
    def calculate_alignment_score(candidate_set, structural_job_set):
        if not structural_job_set:
            return 0.0
        intersect = candidate_set.intersection(structural_job_set)
        return round((len(intersect) / len(structural_job_set)) * 100, 2)


# =====================================================================
# MODULE 5.4: APPLICATION SUBMISSION ENGINE
# =====================================================================
class ApplicationModule(tk.Frame):
    def __init__(self, parent, backend):
        super().__init__(parent, bg="white")
        self.backend = backend
        self.build_ui()

    def build_ui(self):
        entry_panel = tk.LabelFrame(self, text=" Dispatch Transaction Application Pipeline ", bg="white",
                                    font=("Helvetica", 10, "bold"), padx=15, pady=10)
        entry_panel.pack(padx=20, pady=15, fill=tk.X)

        tk.Label(entry_panel, text="Candidate Account Email:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.ent_email = tk.Entry(entry_panel, width=20, bd=2, relief=tk.GROOVE)
        self.ent_email.grid(row=0, column=1, pady=5)
        self.ent_email.insert(0, "candidate@niet.edu.in")

        tk.Label(entry_panel, text="Requisition Code (ID):", bg="white").grid(row=0, column=2, sticky="w", pady=5,
                                                                              padx=10)
        self.ent_jid = tk.Entry(entry_panel, width=12, bd=2, relief=tk.GROOVE)
        self.ent_jid.grid(row=0, column=3, pady=5)
        self.ent_jid.insert(0, "JOB-101")

        tk.Button(entry_panel, text="Execute Submission Lifecycle", command=self.apply_flow, bg="#008080", fg="white",
                  font=("Helvetica", 9, "bold")).grid(row=1, column=0, columnspan=4, pady=10)

        grid_frame = tk.LabelFrame(self, text=" System Wide Ledger Matrix Status Tracker ", bg="white",
                                   font=("Helvetica", 10, "bold"))
        grid_frame.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(grid_frame, columns=("AID", "Candidate", "JID", "Status"), show="headings")
        self.tree.heading("AID", text="App Token Code")
        self.tree.heading("Candidate", text="Candidate Registry")
        self.tree.heading("JID", text="Job Target")
        self.tree.heading("Status", text="State Flag")
        self.tree.pack(fill=tk.BOTH, expand=True)

        tk.Button(self, text="Filter Target Shortlists (List Comprehension Engine)", command=self.filter_shortlists,
                  bg="#228b22", fg="white").pack(pady=10)
        self.refresh_grid(self.backend.applications)

    def refresh_grid(self, source_list):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for app in source_list:
            self.tree.insert("", tk.END, values=(app["app_id"], app["candidate"], app["job_id"], app["status"]))

    def apply_flow(self):
        email = self.ent_email.get().strip()
        jid = self.ent_jid.get().strip()

        if email not in self.backend.users or jid not in self.backend.jobs:
            messagebox.showerror("Relational Integrity Failure",
                                 "Referenced Foreign Key values could not locate master records.")
            return

        try:
            for structural_node in self.backend.applications:
                if structural_node["email"] == email and structural_node["job_id"] == jid:
                    raise DuplicateApplicationException(
                        f"Pipeline constraint error: Application path from '{email}' to '{jid}' already locked.")

            new_aid = f"APP-{random.randint(900, 999)}"
            name = self.backend.users[email]._name

            self.backend.applications.append(
                {"app_id": new_aid, "candidate": name, "email": email, "job_id": jid, "status": "Applied"})
            self.backend.log_transaction("APPLICATION_SUBMIT", "SUCCESS", email)
            self.refresh_grid(self.backend.applications)
            messagebox.showinfo("Ledger Updated", "Application transaction committed into relational maps.")
        except DuplicateApplicationException as dex:
            self.backend.log_transaction("APPLICATION_SUBMIT", "DUPLICATE_REJECT", email)
            messagebox.showerror("Pipeline Intercept", str(dex))

    def filter_shortlists(self):
        isolated_nodes = [node for node in self.backend.applications if
                          node["status"] in ("Shortlisted", "Interview Scheduled")]
        self.refresh_grid(isolated_nodes)


# =====================================================================
# MODULE 5.5: INTERVIEW SCHEDULING CALENDAR MATRIX
# =====================================================================
class InterviewModule(tk.Frame):
    def __init__(self, parent, backend):
        super().__init__(parent, bg="#f4f6f7")
        self.backend = backend
        self.build_ui()

    def build_ui(self):
        form = tk.LabelFrame(self, text=" Map New Panels & Evaluation Windows ", bg="white",
                             font=("Helvetica", 10, "bold"), padx=15, pady=10)
        form.pack(padx=20, pady=15, fill=tk.X)

        tk.Label(form, text="Application Token ID:", bg="white").grid(row=0, column=0, sticky="w", pady=4)
        self.ent_aid = tk.Entry(form, bd=2, relief=tk.GROOVE)
        self.ent_aid.grid(row=0, column=1, pady=4)
        self.ent_aid.insert(0, "APP-901")

        tk.Label(form, text="Timestamp Grid Slot:", bg="white").grid(row=1, column=0, sticky="w", pady=4)
        self.ent_time = tk.Entry(form, bd=2, relief=tk.GROOVE)
        self.ent_time.grid(row=1, column=1, pady=4)
        self.ent_time.insert(0, "2026-06-20 14:00")

        tk.Label(form, text="Lead Interviewer Name:", bg="white").grid(row=2, column=0, sticky="w", pady=4)
        self.ent_panel = tk.Entry(form, bd=2, relief=tk.GROOVE)
        self.ent_panel.grid(row=2, column=1, pady=4)
        self.ent_panel.insert(0, "Prof. Smith")

        tk.Button(form, text="Lock Placement Schedule", command=self.commit_schedule, bg="#2f4f4f", fg="white",
                  font=("Helvetica", 9, "bold")).grid(row=3, column=0, columnspan=2, pady=10)

        grid_frame = tk.LabelFrame(self, text=" Master Orchestration Calendar Records ", bg="white",
                                   font=("Helvetica", 10, "bold"))
        grid_frame.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(grid_frame, columns=("IID", "AID", "Time", "Panel"), show="headings")
        self.tree.heading("IID", text="Interview ID")
        self.tree.heading("AID", text="Application Code")
        self.tree.heading("Time", text="Timeline Coordinates")
        self.tree.heading("Panel", text="Assigned Evaluator")
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.update_calendar()

    def update_calendar(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for s in self.backend.interviews:
            self.tree.insert("", tk.END, values=(s["id"], s["app_id"], s["timestamp"], s["interviewer"]))

    def commit_schedule(self):
        aid = self.ent_aid.get().strip()
        time_str = self.ent_time.get().strip()
        panel = self.ent_panel.get().strip()

        if not aid or not time_str or not panel:
            messagebox.showerror("Data Input Trap", "Execution halted: Form values cannot contain null nodes.")
            return

        try:
            for active_slot in self.backend.interviews:
                if active_slot["timestamp"] == time_str and active_slot["interviewer"].lower() == panel.lower():
                    raise InterviewConflictException(
                        f"Resource Collision Exception: Board Panelist '{panel}' is already assigned to a concurrent terminal board at '{time_str}'.")

            iid = f"INT-{random.randint(80, 99)}"
            self.backend.interviews.append({"id": iid, "app_id": aid, "timestamp": time_str, "interviewer": panel})
            self.backend.log_transaction("INTERVIEW_SCHEDULING", "SUCCESS", panel)
            self.update_calendar()
            messagebox.showinfo("Calendar Locked", "Interview panel successfully mapped to target system matrices.")
        except InterviewConflictException as ice:
            self.backend.log_transaction("INTERVIEW_SCHEDULING", "CONFLICT_ABORT", panel)
            messagebox.showerror("Timeline Intersection", str(ice))


# =====================================================================
# MODULE 5.6: AUTOMATED SYSTEM REPORT DATA GENERATOR PIPELINES
# =====================================================================
class ReportsModule(tk.Frame):
    def __init__(self, parent, backend):
        super().__init__(parent, bg="white")
        self.backend = backend
        self.build_ui()

    def build_ui(self):
        lbl_head = tk.Label(self, text="ADMINISTRATIVE CSV AUDIT PIPELINE", bg="#1c1c1c", fg="white",
                            font=("Helvetica", 11, "bold"), pady=10)
        lbl_head.pack(fill=tk.X)

        txt_brief = (
            "This analytics control center taps directly into historical application logs "
            "using memory-optimized Python Data Generator pipes. Values are streamed "
            "one row at a time to prevent high system overhead during batch operations."
        )
        tk.Label(self, text=txt_brief, font=("Helvetica", 9), fg="#555555", bg="white", wraplength=550, justify="left",
                 pady=20).pack(padx=30)

        tk.Button(self, text="Stream and Export Administrative CSV Audit Sheet", command=self.stream_out, bg="#006400",
                  fg="white", font=("Helvetica", 10, "bold"), padx=15, pady=10).pack(pady=25)

    def data_generator_pipe(self):
        for record in self.backend.transaction_logs:
            yield [record["timestamp"], record["event"], record["status"], record["actor"]]

    def stream_out(self):
        target_path = filedialog.asksaveasfilename(defaultextension=".csv",
                                                   filetypes=[("Comma Separated Values", "*.csv")],
                                                   title="Save System Audit Sheet")
        if not target_path:
            return

        try:
            with open(target_path, mode="w", newline="", encoding="utf-8") as target_file:
                writer = csv.writer(target_file)
                writer.writerow(["TRANSACTION_TIMESTAMP", "EVENT_CLASSIFICATION", "EXECUTION_STATUS", "ACTOR_CONTEXT"])

                stream = self.data_generator_pipe()
                for sequential_row in stream:
                    writer.writerow(sequential_row)

            messagebox.showinfo("Export Successful", f"Data logs written via streaming channels to:\n{target_path}")
        except Exception as ex:
            messagebox.showerror("File Output Operational Error",
                                 f"System failed to complete file operation: {str(ex)}")


# =====================================================================
# SYSTEM APPLICATION ENTRY POINT
# =====================================================================
if __name__ == "__main__":
    central_engine = JobPortalSystem()
    desktop_app = MainApplicationContainer(central_engine)
    desktop_app.mainloop()