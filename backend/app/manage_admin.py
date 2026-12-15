"""Interactive local operator command. No web endpoint can grant this role."""
from sqlalchemy import select

from app.database import SessionLocal
from app.models import User


def main():
    with SessionLocal() as db:
        username = input("输入要管理的现有账号用户名（不是昵称）：").strip()
        user = db.scalar(select(User).where(User.username == username))
        if not user or not user.is_active:
            print("账号不存在或已停用，没有修改。")
            return
        action = "撤销" if user.is_admin else "授予"
        if input(f"确认{action} {user.username}（编号 {user.id}）的管理员权限？输入 YES 确认：") != "YES":
            print("已取消。")
            return
        user.is_admin = not user.is_admin
        db.commit()
        print(f"已{action}管理员权限，请刷新网页。")


if __name__ == "__main__":
    main()
