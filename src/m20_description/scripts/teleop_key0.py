#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
import sys
import termios
import tty
import select
import time

# ===================== 参数 =====================
WHEEL_SPEED = 5.0       # 前后轮速
STEP_ANGLE  = 0.18      # 小碎步幅度
STAND_POS   = [
    0.0, 0.0, -1.57,    # 左前腿
    0.0, 0.0, -1.57,    # 右前腿
    0.0, 0.0, -1.57,    # 左后腿
    0.0, 0.0, -1.57     # 右后腿
]

class M20Teleop(Node):
    def __init__(self):
        super().__init__('m20_teleop')
        self.wheel_pub = self.create_publisher(Float64MultiArray, "/wheel_velocity_controller/commands", 10)
        self.leg_pub   = self.create_publisher(JointTrajectory, "/joint_trajectory_controller/joint_trajectory", 10)
        self.pressed_keys = set()
        
        self.get_logger().info("""
╔════════════════════════════════════════════════╗
║       M20 轮腿正确控制（最终版）                ║
╚════════════════════════════════════════════════╝
  W/S：轮子前后走
  A/D：腿小碎步左右挪（轮子不动）
  空格：停止
  CTRL+C：退出
────────────────────────────────────────────────────
        """)

    # 停轮子
    def stop_wheels(self):
        msg = Float64MultiArray()
        msg.data = [0.0, 0.0, 0.0, 0.0]
        self.wheel_pub.publish(msg)

    # 发腿姿态
    def send_legs(self, pos):
        traj = JointTrajectory()
        traj.joint_names = [
            "fl_hipx_joint","fl_hipy_joint","fl_knee_joint",
            "fr_hipx_joint","fr_hipy_joint","fr_knee_joint",
            "hl_hipx_joint","hl_hipy_joint","hl_knee_joint",
            "hr_hipx_joint","hr_hipy_joint","hr_knee_joint"
        ]
        pt = JointTrajectoryPoint()
        pt.positions = [float(x) for x in pos]
        pt.time_from_start.nanosec = 150000000
        traj.points.append(pt)
        self.leg_pub.publish(traj)

    # ✅ 小碎步向左（轮子不动，只动腿）
    def step_left(self):
        pos = STAND_POS.copy()
        # 左侧腿外摆，右侧腿内收
        pos[0] += STEP_ANGLE  # 左前髋外摆
        pos[6] += STEP_ANGLE  # 左后髋外摆
        pos[3] -= STEP_ANGLE  # 右前髋内收
        pos[9] -= STEP_ANGLE  # 右后髋内收
        self.send_legs(pos)
        time.sleep(0.12)
        self.send_legs(STAND_POS)

    # ✅ 小碎步向右（轮子不动，只动腿）
    def step_right(self):
        pos = STAND_POS.copy()
        # 右侧腿外摆，左侧腿内收
        pos[0] -= STEP_ANGLE
        pos[6] -= STEP_ANGLE
        pos[3] += STEP_ANGLE
        pos[9] += STEP_ANGLE
        self.send_legs(pos)
        time.sleep(0.12)
        self.send_legs(STAND_POS)

def main(args=None):
    rclpy.init(args=args)
    tele = M20Teleop()
    tele.stop_wheels()
    tele.send_legs(STAND_POS)

    old_settings = termios.tcgetattr(sys.stdin)
    tty.setcbreak(sys.stdin.fileno())

    try:
        while True:
            rlist, _, _ = select.select([sys.stdin], [], [], 0.01)
            if rlist:
                ch = sys.stdin.read(1)
                if ch == '\x03':
                    break
                elif ch == ' ':
                    tele.pressed_keys.clear()
                    tele.stop_wheels()
                    tele.send_legs(STAND_POS)
                else:
                    tele.pressed_keys.add(ch.lower())

            # 【核心分离控制】
            # W/S：轮子前后走
            if 'w' in tele.pressed_keys:
                tele.send_legs(STAND_POS)
                tele.wheel_pub.publish(Float64MultiArray(data=[WHEEL_SPEED]*4))
            elif 's' in tele.pressed_keys:
                tele.send_legs(STAND_POS)
                tele.wheel_pub.publish(Float64MultiArray(data=[-WHEEL_SPEED]*4))
            # A/D：轮子不动，腿小碎步左右
            elif 'a' in tele.pressed_keys:
                tele.stop_wheels()
                tele.step_left()
            elif 'd' in tele.pressed_keys:
                tele.stop_wheels()
                tele.step_right()
            # 无按键：停止
            else:
                tele.stop_wheels()
                tele.send_legs(STAND_POS)

    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        tele.stop_wheels()
        tele.send_legs(STAND_POS)
        tele.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
