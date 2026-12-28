"""Bài thử tự tạo một CSDL riêng, thử xong thì xoá. Không đụng dữ liệu thật."""
import os

os.environ["GRABAIR_DB"] = f"GrabAir_thu_{os.getpid()}"

import chon_drone  # noqa: E402
import csdl  # noqa: E402


def pytest_configure():
    csdl.tao_bang(chon_drone.DRONE)


def pytest_unconfigure():
    assert csdl.TEN.startswith("GrabAir_thu_")
    kn = csdl.ket_noi("master", autocommit=True)
    kn.execute(f"ALTER DATABASE [{csdl.TEN}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE")
    kn.execute(f"DROP DATABASE [{csdl.TEN}]")
    kn.close()
