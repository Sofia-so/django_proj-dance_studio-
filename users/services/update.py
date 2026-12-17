from users.models.user import User


def update_user(
        user: User,
        **validated_data
):
    for key, value in validated_data.items():
        setattr(user, key, value)

    user.save(
        update_fields=list(validated_data.keys())
    )
    return user
