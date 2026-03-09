import sys
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QInputDialog
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont


class Account:
    def __init__(self, user_id):
        self.user_id = user_id
        self.conn = sqlite3.connect("bank.db")
        self.cursor = self.conn.cursor()

    def get_balance(self):
        self.cursor.execute("SELECT balance FROM UserData WHERE ID = ?", (self.user_id,))
        result = self.cursor.fetchone()
        if result:
            return result[0]
        return 0.0

    def deposit(self, amount):
        if amount <= 0:
            return False, "Amount must be positive."
        self.cursor.execute(
            "UPDATE UserData SET balance = balance + ? WHERE ID = ?",
            (amount, self.user_id)
        )
        self.conn.commit()
        return True, "Deposit successful."

    def withdraw(self, amount):
        if amount <= 0:
            return False, "Amount must be greater than 0."

        self.cursor.execute(
            "SELECT balance, overdraft_limit FROM UserData WHERE ID = ?",
            (self.user_id,)
        )
        result = self.cursor.fetchone()
        if not result:
            return False, "Account not found."

        balance, overdraft = result
        if amount > balance + overdraft:
            return False, "Insufficient funds (including overdraft limit)."

        self.cursor.execute(
            "UPDATE UserData SET balance = balance - ? WHERE ID = ?",
            (amount, self.user_id)
        )
        self.conn.commit()
        return True, "Withdrawal successful."

    def close(self):
        self.conn.close()


class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bank Login")
        self.setGeometry(300, 200, 400, 250)
        self.setStyleSheet("background-color: #f0f4f8;")

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(40, 30, 40, 30)
        central_widget.setLayout(layout)

        title = QLabel("Welcome to Simple Bank")
        title.setFont(QFont("Arial", 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        layout.addStretch(1)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.username_input.setFixedHeight(40)
        layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setFixedHeight(40)
        layout.addWidget(self.password_input)

        login_btn = QPushButton("Login")
        login_btn.setFixedHeight(45)
        login_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a90e2;
                color: white;
                border-radius: 8px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #357abd;
            }
        """)
        login_btn.clicked.connect(self.try_login)
        layout.addWidget(login_btn)

        layout.addStretch(2)

        self.conn = sqlite3.connect("bank.db")
        self.cursor = self.conn.cursor()

    def try_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "Error", "Please enter username and password.")
            return

        self.cursor.execute(
            "SELECT ID FROM Accounts WHERE username = ? AND password = ?",
            (username, password)
        )
        result = self.cursor.fetchone()

        if result:
            user_id = result[0]
            self.main_window = MainWindow(user_id)
            self.main_window.show()
            self.close()
        else:
            QMessageBox.critical(self, "Login Failed", "Invalid username or password.")

    def closeEvent(self, event):
        self.conn.close()
        event.accept()


class MainWindow(QMainWindow):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.account = Account(user_id)

        self.setWindowTitle("Simple Bank - Dashboard")
        self.setGeometry(300, 200, 480, 380)
        self.setStyleSheet("background-color: #f0f4f8;")

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 30, 40, 30)
        central_widget.setLayout(layout)

        self.balance_label = QLabel()
        self.balance_label.setFont(QFont("Arial", 20, QFont.Bold))
        self.balance_label.setAlignment(Qt.AlignCenter)
        self.update_balance_display()
        layout.addWidget(self.balance_label)

        layout.addStretch(1)

        btn_deposit = QPushButton("Deposit")
        btn_deposit.setFixedHeight(50)
        btn_deposit.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                border-radius: 10px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #27ae60; }
        """)
        btn_deposit.clicked.connect(self.deposit_money)
        layout.addWidget(btn_deposit)

        btn_withdraw = QPushButton("Withdraw")
        btn_withdraw.setFixedHeight(50)
        btn_withdraw.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border-radius: 10px;
                font-size: 16px;
            }
            QPushButton:hover { background-color: #c0392b; }
        """)
        btn_withdraw.clicked.connect(self.withdraw_money)
        layout.addWidget(btn_withdraw)

        btn_refresh = QPushButton("Refresh Balance")
        btn_refresh.setFixedHeight(40)
        btn_refresh.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #7f8c8d; }
        """)
        btn_refresh.clicked.connect(self.update_balance_display)
        layout.addWidget(btn_refresh)

        layout.addStretch(2)

        logout_btn = QPushButton("Logout")
        logout_btn.setFixedHeight(40)
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #7f8c8d;
                color: white;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #636e72; }
        """)
        logout_btn.clicked.connect(self.logout)
        layout.addWidget(logout_btn)

    def update_balance_display(self):
        balance = self.account.get_balance()
        self.balance_label.setText(f"Current Balance:  ${balance:,.2f}")

    def deposit_money(self):
        amount, ok = QInputDialog.getDouble(
            self, "Deposit", "Enter deposit amount:", 0.0, 0.01, 1000000, 2
        )
        if ok:
            success, message = self.account.deposit(amount)
            if success:
                QMessageBox.information(self, "Success", message)
                self.update_balance_display()
            else:
                QMessageBox.warning(self, "Error", message)

    def withdraw_money(self):
        amount, ok = QInputDialog.getDouble(
            self, "Withdraw", "Enter withdrawal amount:", 0.0, 0.01, 1000000, 2
        )
        if ok:
            success, message = self.account.withdraw(amount)
            if success:
                QMessageBox.information(self, "Success", message)
                self.update_balance_display()
            else:
                QMessageBox.warning(self, "Error", message)

    def logout(self):
        reply = QMessageBox.question(
            self, "Logout", "Are you sure you want to logout?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.account.close()
            self.close()
            # Show login window again
            self.login_window = LoginWindow()
            self.login_window.show()

    def closeEvent(self, event):
        self.account.close()
        event.accept()


# ────────────────────────────────────────────────
#               Create database if needed
# ────────────────────────────────────────────────

def init_database():
    conn = sqlite3.connect("bank.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS Accounts (
        ID INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS UserData (
        ID INTEGER PRIMARY KEY,
        balance REAL DEFAULT 0.0,
        overdraft_limit REAL DEFAULT 0.0,
        FOREIGN KEY (ID) REFERENCES Accounts(ID)
    )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_database()

    # Optional: create a test user if table is empty (for development)
    conn = sqlite3.connect("bank.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM Accounts")

    # If no users
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO Accounts (username, password) VALUES (?, ?)", ("test", "1234"))
        user_id = cursor.lastrowid
        cursor.execute("INSERT INTO UserData (ID, balance, overdraft_limit) VALUES (?, ?, ?)",
                       (user_id, 500.0, 200.0))
        conn.commit()
        print("Test user created: username = test   password = 1234")
        
    conn.close()

    app = QApplication(sys.argv)
    window = LoginWindow()
    window.show()
    sys.exit(app.exec_())