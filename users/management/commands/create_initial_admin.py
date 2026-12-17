from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction

from users.services.account_activation import send_activation_email


User = get_user_model()


class Command(BaseCommand):
    help = "Create the initial studio owner."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--first-name", required=True)
        parser.add_argument("--last-name", required=True)
        parser.add_argument("--phone", required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        email = options["email"].strip().lower()

        if User.objects.filter(is_superuser=True).exists():
            raise CommandError(
                "A superuser already exists."
            )

        if User.objects.filter(email=email).exists():
            raise CommandError(
                "A user with this email already exists."
            )

        owner_group, _ = Group.objects.get_or_create(
            name="Owner"
        )

        user = User.objects.create(
            email=email,
            first_name=options["first_name"],
            last_name=options["last_name"],
            phone=options["phone"],
            is_active=False,
            email_verified=False,
            is_staff=False,
            is_superuser=False,
        )

        user.groups.add(owner_group)

        transaction.on_commit(
            lambda: send_activation_email(user)
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"Invitation sent to {email}."
            )
        )
