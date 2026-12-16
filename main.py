"""索隆桌宠入口。

    python main.py          控制台启动，能看到日志
    python -m zoro_pet      以包的方式启动
双击 启动桌宠.bat 则无控制台运行。
"""
import sys

from zoro_pet.app import main

if __name__ == "__main__":
    sys.exit(main())
