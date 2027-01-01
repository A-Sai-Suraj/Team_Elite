from locust import HttpUser, task, between


class CampusStudentUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        resp = self.client.post(
            "/api/v1/auth/login",
            json={"email": "student@campusassist.edu", "password": "Student@123"},
        )
        if resp.status_code == 200:
            self.token = resp.json()["access_token"]
            self.headers = {"Authorization": f"Bearer {self.token}"}
        else:
            self.headers = {}

    @task(4)
    def ask_fee_deadline(self):
        self.client.post(
            "/api/v1/chat/query",
            json={"query": "What is the fee payment deadline?"},
            headers=self.headers,
        )

    @task(2)
    def list_deadlines(self):
        self.client.get("/api/v1/deadlines", headers=self.headers)

    @task(2)
    def list_documents(self):
        self.client.get("/api/v1/documents", headers=self.headers)

    @task(1)
    def list_tickets(self):
        self.client.get("/api/v1/tickets", headers=self.headers)
