from app.extensions import db
from app.models.security import Permission, Role, RoleCode, User
from app.permissions.permissions import PERMISSION_DEFINITIONS, ROLE_DEFAULT_PERMISSIONS

DEMO_USERS = [
    {"username": "admin", "email": "admin@gestboulan.local", "password": "Admin@123456",
     "full_name": "Administrateur", "roles": [RoleCode.ADMINISTRATEUR]},
    {"username": "directeur", "email": "directeur@gestboulan.local", "password": "Directeur@123456",
     "full_name": "Directeur", "roles": [RoleCode.DIRECTEUR]},
    {"username": "resp_prod", "email": "production@gestboulan.local", "password": "Production@123456",
     "full_name": "Responsable production", "roles": [RoleCode.RESPONSABLE_PRODUCTION]},
    {"username": "magasinier", "email": "magasinier@gestboulan.local", "password": "Magasinier@123456",
     "full_name": "Magasinier", "roles": [RoleCode.MAGASINIER]},
    {"username": "qualite", "email": "qualite@gestboulan.local", "password": "Qualite@123456",
     "full_name": "Responsable qualité", "roles": [RoleCode.RESPONSABLE_QUALITE]},
    {"username": "commercial", "email": "commercial@gestboulan.local", "password": "Commercial@123456",
     "full_name": "Commercial", "roles": [RoleCode.COMMERCIAL]},
    {"username": "comptable", "email": "comptable@gestboulan.local", "password": "Comptable@123456",
     "full_name": "Comptable", "roles": [RoleCode.COMPTABLE]},
    {"username": "operateur", "email": "operateur@gestboulan.local", "password": "Operateur@123456",
     "full_name": "Opérateur", "roles": [RoleCode.OPERATEUR]},
]


def ensure_base_data():
    """Crée idempotemment permissions, rôles et comptes de démonstration."""
    for code, description in PERMISSION_DEFINITIONS.items():
        if not Permission.query.filter_by(code=code).first():
            db.session.add(Permission(code=code, description=description))

    for role_code, perms in ROLE_DEFAULT_PERMISSIONS.items():
        role = Role.query.filter_by(code=role_code).first()
        if not role:
            role = Role(code=role_code, name=_role_name(role_code))
            db.session.add(role)
        role.permissions = [
            p for p in Permission.query.filter(Permission.code.in_(perms)).all()
        ]

    for demo in DEMO_USERS:
        user = User.query.filter_by(username=demo["username"]).first()
        if not user:
            user = User(
                username=demo["username"],
                email=demo["email"],
                password=demo["password"],
                full_name=demo["full_name"],
            )
            db.session.add(user)
        roles = [Role.query.filter_by(code=r.value).one() for r in demo["roles"]]
        user.roles = roles

    db.session.commit()


def _role_name(role_code):
    return {
        "ADMINISTRATEUR": "Administrateur",
        "DIRECTEUR": "Directeur",
        "RESPONSABLE_PRODUCTION": "Responsable production",
        "MAGASINIER": "Magasinier",
        "RESPONSABLE_QUALITE": "Responsable qualité",
        "COMMERCIAL": "Commercial",
        "COMPTABLE": "Comptable",
        "OPERATEUR": "Opérateur",
    }.get(role_code, role_code)
