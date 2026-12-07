import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.config import get_settings
from app.db import async_url
from app.models import Base, Membership, Organization, User, Workspace


def test_metadata_has_expected_tables():
    assert set(Base.metadata.tables) == {"organizations", "workspaces", "users", "memberships"}


@pytest.fixture
async def session():
    """Real DB session inside a transaction that is always rolled back (leaves no data)."""
    engine = create_async_engine(async_url(get_settings().database_url))
    async with engine.connect() as conn:
        trans = await conn.begin()
        async with AsyncSession(bind=conn, expire_on_commit=False) as s:
            yield s
        await trans.rollback()
    await engine.dispose()


async def make_graph(s: AsyncSession):
    org = Organization(name="Acme")
    s.add(org)
    await s.flush()  # flush = send INSERT now (inside the transaction) so ids are generated
    ws = Workspace(organization_id=org.id, name="HR")
    user = User(email="a@example.com", password_hash="x")
    s.add_all([ws, user])
    await s.flush()
    return org, ws, user


@pytest.mark.live
async def test_user_can_belong_to_two_workspaces(session):
    org, hr, user = await make_graph(session)
    eng = Workspace(organization_id=org.id, name="Eng")
    session.add(eng)
    await session.flush()
    session.add_all(
        [
            Membership(workspace_id=hr.id, user_id=user.id, role="admin"),
            Membership(workspace_id=eng.id, user_id=user.id),  # default role
        ]
    )
    await session.flush()
    rows = (
        (
            await session.execute(
                text("select role from memberships where user_id = :u order by role"),
                {"u": user.id},
            )
        )
        .scalars()
        .all()
    )
    assert rows == ["admin", "member"]


@pytest.mark.live
async def test_duplicate_membership_rejected(session):
    _, ws, user = await make_graph(session)
    session.add(Membership(workspace_id=ws.id, user_id=user.id))
    await session.flush()
    session.add(Membership(workspace_id=ws.id, user_id=user.id))
    with pytest.raises(IntegrityError):
        await session.flush()


@pytest.mark.live
async def test_invalid_role_rejected(session):
    _, ws, user = await make_graph(session)
    session.add(Membership(workspace_id=ws.id, user_id=user.id, role="superuser"))
    with pytest.raises(IntegrityError):
        await session.flush()


@pytest.mark.live
async def test_deleting_workspace_removes_its_memberships(session):
    _, ws, user = await make_graph(session)
    session.add(Membership(workspace_id=ws.id, user_id=user.id))
    await session.flush()
    await session.execute(text("delete from workspaces where id = :w"), {"w": ws.id})
    left = (await session.execute(text("select count(*) from memberships"))).scalar_one()
    assert left == 0
