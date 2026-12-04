"""Client for the users API."""

import json, os
from typing import Optional, List, Dict, Any
import httpx


class userClient:
    def __init__(self, baseUrl, token=None):
        self.baseUrl = baseUrl
        self.token = token

    def get_user(self, id) -> Optional[Dict]:
        try:
            r = httpx.get(self.baseUrl + "/users/" + str(id), headers={"Authorization": self.token})
            if r.status_code == 200:
                return r.json()
        except:
            print("could not get user " + str(id))
        return None

    def create_users(self, names: List[str], tags=None) -> List[Dict[str, Any]]:
        created = []
        request_tags = [*(tags or []), "bulk"]
        for i in range(len(names)):
            body = json.dumps({"name": names[i], "tags": request_tags})
            r = httpx.post(self.baseUrl + "/users", content=body)
            if r.json()["active"] == True:
                created.append(r.json())
        return created

    def wait_for_user(self, id):
        # loop
        for attempt in range(30):
            if self.get_user(id) != None:
                return True
        return False
