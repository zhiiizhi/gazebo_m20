import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, TimerAction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    pkg_m20 = get_package_share_directory('m20_description')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')
    
    # 读取URDF模型
    urdf_file = os.path.join(pkg_m20, 'urdf', 'M20.urdf')
    with open(urdf_file, 'r') as f:
        robot_description_content = f.read()
    
    # 核心：设置机器人初始站立姿态，膝盖弯曲90度，落地不穿透
# 核心：设置机器人初始站立姿态，膝盖弯曲90度，落地无冲击误差
    initial_joint_positions = {
        # 左前腿
        "fl_hipx_joint": 0.0,
        "fl_hipy_joint": 0.0,
        "fl_knee_joint": -1.57,
        "fl_wheel_joint": 0.0,
        # 右前腿
        "fr_hipx_joint": 0.0,
        "fr_hipy_joint": 0.0,
        "fr_knee_joint": -1.57,
        "fr_wheel_joint": 0.0,
        # 左后腿
        "hl_hipx_joint": 0.0,
        "hl_hipy_joint": 0.0,
        "hl_knee_joint": -1.57,
        "hl_wheel_joint": 0.0,
        # 右后腿
        "hr_hipx_joint": 0.0,
        "hr_hipy_joint": 0.0,
        "hr_knee_joint": -1.57,
        "hr_wheel_joint": 0.0,
    }


    robot_description = {
        'robot_description': robot_description_content,
        'initial_joint_positions': initial_joint_positions
    }
    
    # 启动Gazebo，优化物理引擎精度，防穿透
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_gazebo_ros, 'launch', 'gazebo.launch.py')
        ),
        launch_arguments={
            'physics': 'ode',
            'physics_args': ['--solver', 'quick', '--iters', '100', '--dt', '0.001'],
            'verbose': 'true'
        }.items()
    )
    
    # 启动机器人状态发布器，带初始关节位置
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[robot_description]
    )
    
    # 1. 先加载关节状态广播器，必须第一个启动，提供关节反馈
    load_joint_state_broadcaster = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
        output='screen'
    )

    # 2. 延迟2s加载腿部轨迹控制器，确保状态广播器就绪
    load_joint_trajectory_controller = TimerAction(
        period=2.0,
        actions=[
            Node(
                package='controller_manager',
                executable='spawner',
                arguments=['joint_trajectory_controller', '--controller-manager', '/controller_manager'],
                output='screen'
            )
        ]
    )

    # 3. 延迟3s加载轮子速度控制器
    load_wheel_velocity_controller = TimerAction(
        period=3.0,
        actions=[
            Node(
                package='controller_manager',
                executable='spawner',
                arguments=['wheel_velocity_controller', '--controller-manager', '/controller_manager'],
                output='screen'
            )
        ]
    )
    
    # 4. 最后延迟4s spawn机器人，确保控制器全就绪，落地即受控
    spawn_entity = TimerAction(
        period=4.0,
        actions=[
            Node(
                package='gazebo_ros',
                executable='spawn_entity.py',
                arguments=['-topic', 'robot_description', '-entity', 'm20_robot', '-x', '0', '-y', '0', '-z', '1.0'],
                output='screen'
            )
        ]
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        # 严格按顺序启动：先控制器，后机器人
        load_joint_state_broadcaster,
        load_joint_trajectory_controller,
        load_wheel_velocity_controller,
        spawn_entity,
    ])
