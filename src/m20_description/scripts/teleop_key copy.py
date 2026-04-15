#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
import sys
import termios
import tty

# 速度（非常稳，不翻车）
BASE_SPEED = 10.0
TURN_BIAS  = 4.5

class M20Teleop(Node):
    def __init__(self):
        super().__init__('m20_teleop')
        # 只发布轮子！！！绝对不碰腿！！！
        self.wheel_pub = self.create_publisher(
            Float64MultiArray,
            "/wheel_velocity_controller/commands",
            10
        )
        self.get_logger().info("""
--- 纯轮子安全控制（永不跪）---
W : 前进
S : 后退
A : 平滑左转
D : 平滑右转
空格 : 停止
-------------------------------
""")

    def stop(self):
        msg = Float64MultiArray()
        msg.data = [0.0, 0.0, 0.0, 0.0]
        self.wheel_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    tele = M20Teleop()
    tele.stop()

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    tty.setraw(fd)

    try:
        while True:
            key = sys.stdin.read(1)

            # 前进
            if key == 'w':
                msg = Float64MultiArray()
                msg.data = [BASE_SPEED, BASE_SPEED, BASE_SPEED, BASE_SPEED]
                tele.wheel_pub.publish(msg)

            # 后退
            elif key == 's':
                msg = Float64MultiArray()
                msg.data = [-BASE_SPEED, -BASE_SPEED, -BASE_SPEED, -BASE_SPEED]
                tele.wheel_pub.publish(msg)

            # 左转：左轮慢，右轮快
            elif key == 'd':
                left = BASE_SPEED - TURN_BIAS
                right = BASE_SPEED
                msg = Float64MultiArray()
                msg.data = [left, right, left, right]
                tele.wheel_pub.publish(msg)

            # 右转：右轮慢，左轮快
            elif key == 'a':
                left = BASE_SPEED
                right = BASE_SPEED - TURN_BIAS
                msg = Float64MultiArray()
                msg.data = [left, right, left, right]
                tele.wheel_pub.publish(msg)

            # 停止
            elif key == ' ':
                tele.stop()

            # 退出
            elif key == '\x03':
                break

    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        tele.stop()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
