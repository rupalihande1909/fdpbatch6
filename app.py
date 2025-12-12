import sqlite3
from typing import Optional

import pandas as pd
import streamlit as st




DB_PATH = "data.db"


def get_connection(path: str = DB_PATH) -> sqlite3.Connection:
	"""Return a new SQLite connection."""
	conn = sqlite3.connect(path)
	# Ensure row access by name when needed
	conn.row_factory = sqlite3.Row
	return conn


def create_table() -> None:
	"""Create the contacts table if it doesn't already exist."""
	with get_connection() as conn:
		conn.execute(
			"""
			CREATE TABLE IF NOT EXISTS contacts (
				id INTEGER PRIMARY KEY AUTOINCREMENT,
				name TEXT NOT NULL,
				age INTEGER,
				email TEXT UNIQUE,
				country TEXT
			)
			"""
		)


def insert_contact(name: str, age: Optional[int], email: str, country: str) -> int:
	"""Insert a new contact and return the new record's id."""
	with get_connection() as conn:
		cur = conn.execute(
			"INSERT INTO contacts (name, age, email, country) VALUES (?, ?, ?, ?)",
			(name, age, email, country),
		)
		return cur.lastrowid


def view_all_contacts() -> pd.DataFrame:
	"""Return all contacts as a pandas DataFrame."""
	with get_connection() as conn:
		df = pd.read_sql_query("SELECT * FROM contacts ORDER BY id", conn)
	return df


def get_contact(contact_id: int) -> Optional[sqlite3.Row]:
	"""Fetch a single contact by id. Returns sqlite3.Row or None."""
	with get_connection() as conn:
		cur = conn.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
		row = cur.fetchone()
	return row


def update_contact(contact_id: int, name: str, age: Optional[int], email: str, country: str) -> None:
	"""Update fields for a given contact id."""
	with get_connection() as conn:
		conn.execute(
			"UPDATE contacts SET name = ?, age = ?, email = ?, country = ? WHERE id = ?",
			(name, age, email, country, contact_id),
		)


def delete_contact(contact_id: int) -> None:
	"""Delete a contact by id."""
	with get_connection() as conn:
		conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))


def main() -> None:
	"""Streamlit app main function."""
	st.set_page_config(page_title="Streamlite SQL App", layout="wide")
	st.title("SQLite CRUD — Streamlit Demo")

	# Ensure DB and table exist on startup
	create_table()

	tabs = st.tabs(["Create", "Read", "Update", "Delete"])

	# ---------- Create Tab ----------
	with tabs[0]:
		st.header("Add a new contact")
		# Use an explicit form so the submit action is clear
		with st.form("create_form", clear_on_submit=True):
			name = st.text_input("Name", max_chars=100)
			age = st.number_input("Age", min_value=0, max_value=150, step=1, value=0)
			email = st.text_input("Email")
			country = st.text_input("Country")
			submitted = st.form_submit_button("Add contact")

			if submitted:
				if not name.strip():
					st.error("Name is required.")
				else:
					try:
						new_id = insert_contact(name.strip(), int(age) if age else None, email.strip(), country.strip())
						st.success(f"Contact added with id={new_id}")
					except sqlite3.IntegrityError as e:
						st.error(f"Database error: {e}")

	# ---------- Read Tab ----------
	with tabs[1]:
		st.header("All contacts")
		df = view_all_contacts()
		if df.empty:
			st.info("No contacts found. Add some from the Create tab.")
		else:
			# Display a dataframe with a simple download option
			st.dataframe(df)
			csv = df.to_csv(index=False).encode("utf-8")
			st.download_button("Download CSV", csv, "contacts.csv", "text/csv")

	# ---------- Update Tab ----------
	with tabs[2]:
		st.header("Update an existing contact")
		df_up = view_all_contacts()
		if df_up.empty:
			st.info("No contacts to update.")
		else:
			# Build label list for selectbox
			options = df_up["id"].tolist()
			selected_id = st.selectbox("Select contact id to edit", options)
			contact = get_contact(int(selected_id))
			if contact:
				with st.form("update_form"):
					name_u = st.text_input("Name", value=contact["name"])
					age_u = st.number_input("Age", min_value=0, max_value=150, step=1, value=contact["age"] if contact["age"] is not None else 0)
					email_u = st.text_input("Email", value=contact["email"] if contact["email"] is not None else "")
					country_u = st.text_input("Country", value=contact["country"] if contact["country"] is not None else "")
					updated = st.form_submit_button("Save changes")
					if updated:
						try:
							update_contact(int(selected_id), name_u.strip(), int(age_u) if age_u else None, email_u.strip(), country_u.strip())
							st.success("Contact updated successfully")
						except sqlite3.IntegrityError as e:
							st.error(f"Database error: {e}")

	# ---------- Delete Tab ----------
	with tabs[3]:
		st.header("Delete a contact")
		df_del = view_all_contacts()
		if df_del.empty:
			st.info("No contacts to delete.")
		else:
			options = df_del["id"].tolist()
			selected_del = st.selectbox("Select contact id to delete", options, key="del_select")
			contact_del = get_contact(int(selected_del))
			if contact_del:
				st.write("**Selected contact**")
				st.write({k: contact_del[k] for k in contact_del.keys()})
				# Confirmation using a form to avoid accidental deletes
				with st.form("delete_form"):
					confirm = st.checkbox("I confirm I want to delete this contact")
					delete_btn = st.form_submit_button("Delete")
					if delete_btn:
						if not confirm:
							st.warning("Please confirm deletion by checking the box.")
						else:
							delete_contact(int(selected_del))
							st.success("Contact deleted")


if __name__ == "__main__":

	main()
