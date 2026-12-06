import hashlib
import secrets
from django.db import models
from django.utils import timezone


class Account(models.Model):
    username = models.CharField(max_length=60, unique=True)
    password_hash = models.CharField(max_length=128)
    salt = models.CharField(max_length=32)
    created_at = models.DateTimeField(default=timezone.now)

    def set_password(self, raw):
        self.salt = secrets.token_hex(8)
        self.password_hash = _hash(raw, self.salt)

    def check_password(self, raw):
        return secrets.compare_digest(self.password_hash, _hash(raw, self.salt))


def _hash(raw, salt):
    return hashlib.pbkdf2_hmac("sha256", raw.encode(), salt.encode(), 60000).hex()


class Token(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="tokens")
    key = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    @classmethod
    def issue(cls, account):
        return cls.objects.create(account=account, key=secrets.token_hex(24))


class Note(models.Model):
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="notes")
    title = models.CharField(max_length=200)
    body = models.TextField(blank=True, default="")
    tags = models.CharField(max_length=200, blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]
