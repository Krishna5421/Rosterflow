"""Seed a demo company so the assessment website can be explored.

Creates one company, two clients with processes/holidays/staffing, one pod,
employees and operating rules. Safe to run repeatedly (get_or_create).

    uv run python manage.py seed_demo --manager-password ... --agent-password ...

The two passwords create (or update) two Django users whose emails match seeded
employees, which is how the API links an account to an employee record.
"""

from datetime import date, time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from roster.models import Client, Company, Employee, OperatingRule, Pod

User = get_user_model()

COMPANY_NAME = "Demo Support Co"

CLIENTS = [
    {
        "client_code": "ACME",
        "name": "Acme Retail",
        "industry": "D2C Retail",
        "description": "Customer support for a D2C lifestyle brand.",
        "processes": [
            {
                "code": "cs",
                "name": "Customer Support",
                "required_employees": 2,
                "operating_days": [0, 1, 2, 3, 4, 5, 6],
            },
            {
                "code": "acc",
                "name": "Abandoned Cart Conversion",
                "required_employees": 1,
                "operating_days": [0, 1, 2, 3, 4],
            },
        ],
        "public_holidays": [
            {"date": "2026-01-26", "name": "Republic Day"},
            {"date": "2026-08-15", "name": "Independence Day"},
        ],
        "staffing_requirements": {
            "min_staff_per_day": 2,
            "min_staff_per_process": {"cs": 2, "acc": 1},
            "recommended_headcount": 6,
        },
        "rules": [
            {"process": "cs", "weekdays": [0, 1, 2, 3, 4, 5, 6], "sunday": True, "min_staff": 2},
            {"process": "acc", "weekdays": [0, 1, 2, 3, 4], "sunday": False, "min_staff": 1},
        ],
    },
    {
        "client_code": "NOVA",
        "name": "Nova Wellness",
        "industry": "Health & Wellness",
        "description": "Retention and NDR support for a wellness brand.",
        "processes": [
            {"code": "retention", "name": "Retention", "required_employees": 1, "operating_days": [0, 1, 2, 3, 4]},
            {"code": "ndr", "name": "NDR Support", "required_employees": 1, "operating_days": [0, 1, 2, 3, 4, 5]},
        ],
        "public_holidays": [{"date": "2026-01-26", "name": "Republic Day"}],
        "staffing_requirements": {"min_staff_per_day": 1, "min_staff_per_process": {"retention": 1, "ndr": 1}},
        "rules": [
            {"process": "retention", "weekdays": [0, 1, 2, 3, 4], "sunday": False, "min_staff": 1},
            {"process": "ndr", "weekdays": [0, 1, 2, 3, 4, 5], "sunday": False, "min_staff": 1},
        ],
    },
]

EMPLOYEES = [
    ("1", "Ananya", "Sharma", "ananya.sharma@demo.test", "manager", 4, "acme", "cs"),
    ("2", "Aarav", "Verma", "aarav.verma@demo.test", "agent", 6, "acme", "cs"),
    ("3", "Priya", "Iyer", "priya.iyer@demo.test", "senior_agent", 5, "acme", "cs"),
    ("4", "Rohan", "Patel", "rohan.patel@demo.test", "agent", 0, "acme", "acc"),
    ("5", "Aditi", "Nair", "aditi.nair@demo.test", "agent", 2, "nova", "retention"),
    ("6", "Kabir", "Mehta", "kabir.mehta@demo.test", "qa_analyst", 6, "nova", "ndr"),
    ("7", "Meera", "Rao", "meera.rao@demo.test", "agent", 0, "acme", "cs"),
    ("8", "Ishaan", "Gupta", "ishaan.gupta@demo.test", "agent", 1, "acme", "cs"),
    ("9", "Kavya", "Menon", "kavya.menon@demo.test", "agent", 2, "acme", "cs"),
    ("10", "Vihaan", "Joshi", "vihaan.joshi@demo.test", "agent", 3, "acme", "cs"),
    ("11", "Sana", "Khan", "sana.khan@demo.test", "agent", 4, "acme", "cs"),
    ("12", "Aditya", "Reddy", "aditya.reddy@demo.test", "senior_agent", 5, "acme", "cs"),
    ("13", "Nisha", "Kulkarni", "nisha.kulkarni@demo.test", "agent", 6, "acme", "cs"),
    ("14", "Arjun", "Desai", "arjun.desai@demo.test", "agent", 0, "acme", "acc"),
    ("15", "Pooja", "Bhat", "pooja.bhat@demo.test", "agent", 1, "acme", "acc"),
    ("16", "Dev", "Malhotra", "dev.malhotra@demo.test", "agent", 2, "acme", "acc"),
    ("17", "Tara", "Chopra", "tara.chopra@demo.test", "agent", 3, "acme", "acc"),
    ("18", "Neel", "Kapoor", "neel.kapoor@demo.test", "agent", 4, "acme", "acc"),
    ("19", "Riya", "Saxena", "riya.saxena@demo.test", "agent", 5, "nova", "retention"),
    ("20", "Manav", "Bose", "manav.bose@demo.test", "agent", 6, "nova", "retention"),
    ("21", "Simran", "Gill", "simran.gill@demo.test", "senior_agent", 0, "nova", "retention"),
    ("22", "Yash", "Mishra", "yash.mishra@demo.test", "agent", 1, "nova", "retention"),
    ("23", "Diya", "Pillai", "diya.pillai@demo.test", "agent", 2, "nova", "ndr"),
    ("24", "Kunal", "Sethi", "kunal.sethi@demo.test", "agent", 3, "nova", "ndr"),
    ("25", "Ira", "Mukherjee", "ira.mukherjee@demo.test", "agent", 4, "nova", "ndr"),
    ("26", "Reyansh", "Patil", "reyansh.patil@demo.test", "agent", 5, "nova", "ndr"),
    ("27", "Lavanya", "Shetty", "lavanya.shetty@demo.test", "agent", 6, "nova", "ndr"),
    ("28", "Om", "Chawla", "om.chawla@demo.test", "qa_analyst", 0, "nova", "ndr"),
    ("29", "Saanvi", "Das", "saanvi.das@demo.test", "agent", 1, "acme", "cs"),
    ("30", "Pranav", "Rana", "pranav.rana@demo.test", "agent", 2, "acme", "cs"),
]

LEGACY_EMPLOYEE_CODES = {str(index): f"EMP-{index:03d}" for index in range(1, 7)}
DEMO_LOGINS = (
    ("ananya.sharma@demo.test", "manager@demo.test", True),
    ("aarav.verma@demo.test", "agent@demo.test", False),
)


class Command(BaseCommand):
    help = "Create demo roster data and two login accounts for the website."

    def add_arguments(self, parser):
        parser.add_argument("--manager-password", required=True)
        parser.add_argument("--agent-password", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        company, _ = Company.objects.get_or_create(
            name=COMPANY_NAME,
            defaults={
                "description": "Customer-experience partner for D2C brands.",
                "contact_email": "ops@demo.test",
                "timezone": "Asia/Kolkata",
            },
        )

        clients = {}
        for spec in CLIENTS:
            client, _ = Client.objects.update_or_create(
                company=company,
                client_code=spec["client_code"],
                defaults={
                    "name": spec["name"],
                    "industry": spec["industry"],
                    "description": spec["description"],
                    "processes": spec["processes"],
                    "public_holidays": spec["public_holidays"],
                    "staffing_requirements": spec["staffing_requirements"],
                    "is_active": True,
                },
            )
            clients[spec["client_code"].lower()] = client
            for rule in spec["rules"]:
                OperatingRule.objects.update_or_create(
                    company=company,
                    client=client,
                    process=rule["process"],
                    defaults={
                        "operating_weekdays": rule["weekdays"],
                        "sunday_operational": rule["sunday"],
                        "public_holiday_operational": False,
                        "min_staff_per_day": rule["min_staff"],
                        "shift_start_time": time(9),
                        "shift_end_time": time(18),
                        "is_active": True,
                    },
                )

        pod, _ = Pod.objects.get_or_create(company=company, name="Pod Alpha")

        employees = []
        for code, first, last, email, role, off_day, client_key, process in EMPLOYEES:
            employee = Employee.objects.filter(
                company=company,
                employee_code=LEGACY_EMPLOYEE_CODES.get(code, code),
            ).first()
            if employee:
                employee.employee_code = code
                employee.save(update_fields=["employee_code"])
            employee, _ = Employee.objects.update_or_create(
                company=company,
                employee_code=code,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "email": email,
                    "role": role,
                    "employment_status": Employee.EmploymentStatus.ACTIVE,
                    "date_of_joining": date(2024, 1, 15),
                    "weekly_off_day": off_day,
                    "available_from": time(9),
                    "available_to": time(18),
                    "pod": pod,
                    "current_client": clients[client_key],
                    "current_process": process,
                    "assignment_started_on": date(2025, 1, 1),
                },
            )
            employees.append(employee)

        pod.lead = employees[0]
        pod.full_clean()
        pod.save()

        for email, legacy_email, is_manager in DEMO_LOGINS:
            user = User.objects.filter(username=email).first()
            if user is None:
                user = User.objects.filter(username=legacy_email).first()
            if user is None:
                user = User(username=email)
            user.username = email
            user.email = email
            if is_manager:
                user.is_staff = True
            user.set_password(
                options["manager_password"] if is_manager else options["agent_password"]
            )
            user.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {company.name}: {len(employees)} employees, "
                f"{len(clients)} clients, 1 pod and operating rules.\n"
                "Company view: ananya.sharma@demo.test (staff/manager)\n"
                "Employee view: aarav.verma@demo.test (agent)"
            )
        )
