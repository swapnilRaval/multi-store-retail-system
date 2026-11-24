import os
import csv
import xml.etree.ElementTree as ET
from decimal import Decimal
from sqlalchemy.orm import Session
from platform.db.session import SessionLocal
from platform.db.models import (
    Store, Device, Staff, BusinessAccount, Department, Item
)

DATA_PACKAGE_DIR = os.getenv("DATA_PACKAGE_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data_package")))


def seed_master_data(db: Session):
    print("Seeding master data from:", DATA_PACKAGE_DIR)

    # 1. Stores
    stores_path = os.path.join(DATA_PACKAGE_DIR, "master", "stores.csv")
    if os.path.exists(stores_path):
        with open(stores_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                store = db.query(Store).filter_by(store_id=row["store_id"]).first()
                if not store:
                    store = Store(
                        store_id=row["store_id"],
                        name=row["store_name"],
                        address=row["address"],
                        city=row["city"],
                        state=row["state"],
                        timezone=row.get("timezone", "America/Los_Angeles")
                    )
                    db.add(store)
        db.commit()
        print("Stores seeded.")

    # 2. Devices
    devices_path = os.path.join(DATA_PACKAGE_DIR, "master", "devices.csv")
    if os.path.exists(devices_path):
        with open(devices_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                dev = db.query(Device).filter_by(store_id=row["store_id"], device_id=row["device_id"]).first()
                if not dev:
                    dev = Device(
                        store_id=row["store_id"],
                        device_id=row["device_id"],
                        device_type=row["device_type"],
                        display_name=row["display_name"],
                        is_known_master=True
                    )
                    db.add(dev)
        db.commit()
        print("Devices seeded.")

    # 3. Staff
    staff_path = os.path.join(DATA_PACKAGE_DIR, "master", "staff.csv")
    if os.path.exists(staff_path):
        with open(staff_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                st = db.query(Staff).filter_by(store_id=row["store_id"], staff_id=row["staff_id"]).first()
                if not st:
                    st = Staff(
                        store_id=row["store_id"],
                        staff_id=row["staff_id"],
                        name=row["name"],
                        role=row["role"],
                        is_known_master=True
                    )
                    db.add(st)
        db.commit()
        print("Staff seeded.")

    # 4. Business Accounts
    accounts_path = os.path.join(DATA_PACKAGE_DIR, "business_accounts.csv")
    if os.path.exists(accounts_path):
        with open(accounts_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                acc = db.query(BusinessAccount).filter_by(account_id=row["account_id"]).first()
                if not acc:
                    acc = BusinessAccount(
                        account_id=row["account_id"],
                        business_name=row["business_name"],
                        home_store=row["home_store"],
                        credit_limit=Decimal(row["credit_limit"]),
                        terms=row["terms"],
                        status=row["status"],
                        is_known_master=True
                    )
                    db.add(acc)
        db.commit()
        print("Business accounts seeded.")

    # 5. Departments and Items from PRICELIST_*.xml
    outbox_dir = os.path.join(DATA_PACKAGE_DIR, "outbox")
    for pl_file in ["PRICELIST_BL01.xml", "PRICELIST_BL02.xml"]:
        pl_path = os.path.join(outbox_dir, pl_file)
        if not os.path.exists(pl_path):
            continue
        tree = ET.parse(pl_path)
        root = tree.getroot()

        # Departments
        depts_elem = root.find("Departments")
        if depts_elem is not None:
            for d in depts_elem.findall("Department"):
                code = d.attrib.get("code")
                dept = db.query(Department).filter_by(code=code).first()
                if not dept:
                    dept = Department(
                        code=code,
                        name=d.attrib.get("name", ""),
                        default_tax_group=d.attrib.get("defaultTaxGroup"),
                        min_age=int(d.attrib.get("minAge", 0)),
                        is_known_master=True
                    )
                    db.add(dept)
            db.commit()

        # Items
        items_elem = root.find("Items")
        if items_elem is not None:
            for item_elem in items_elem.findall("Item"):
                code = item_elem.attrib.get("code")
                variant = item_elem.attrib.get("variant", "000")
                item = db.query(Item).filter_by(item_code=code, variant_code=variant).first()
                if not item:
                    item = Item(
                        item_code=code,
                        variant_code=variant,
                        description=item_elem.attrib.get("description", ""),
                        department_code=item_elem.attrib.get("dept"),
                        price=Decimal(item_elem.attrib.get("price", "0.00")),
                        tax_group=item_elem.attrib.get("taxGroup", "T0"),
                        min_age=int(item_elem.attrib.get("minAge", 0)),
                        unit=item_elem.attrib.get("unit", "EA"),
                        containers=int(item_elem.attrib.get("containers", 0)),
                        active=(item_elem.attrib.get("active") == "Y"),
                        is_known_master=True
                    )
                    db.add(item)
            db.commit()
        print(f"Departments and items seeded from {pl_file}.")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_master_data(db)
        print("Master data seeding complete!")
    finally:
        db.close()
