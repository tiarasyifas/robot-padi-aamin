import os
import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():

    pkg_project_name = 'robotpadi'
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    pkg_path = get_package_share_directory(pkg_project_name)
    pkg_ros_gz_sim = get_package_share_directory('ros_gz_sim')

    model_path = os.path.join(pkg_path, 'models')
    world_file = os.path.join(pkg_path, 'worlds', 'worlds.sdf')
    robot_file = os.path.join(pkg_path, 'urdf', 'main.xacro')
    rviz_file = os.path.join(pkg_path, 'rviz', 'view.rviz')

    set_env_vars = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=os.pathsep.join([
            os.environ.get('GZ_SIM_RESOURCE_PATH', ''),
            model_path
        ])
    )

    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': f'-r {world_file} -v 1'}.items()
    )

    robot_description = xacro.process_file(robot_file).toxml()
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[{
            'use_sim_time': use_sim_time,
            'robot_description': robot_description
        }]
    )

    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', '/robot_description',
            '-name', 'my_robot',
            '-x', '13.0',
            '-y', '0.8',
            '-z', '0.5'
        ],
        output='screen'
    )

    gz_ros_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/cmd_vel@geometry_msgs/msg/Twist@gz.msgs.Twist',
            '/odom@nav_msgs/msg/Odometry@gz.msgs.Odometry',
            '/scan@sensor_msgs/msg/LaserScan@gz.msgs.LaserScan',
            '/joint_states@sensor_msgs/msg/JointState@gz.msgs.Model',
            '/imu/data@sensor_msgs/msg/Imu@gz.msgs.IMU'
        ],
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_file],
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen'
    )

    twist_mux_params = os.path.join(pkg_path, 'config', 'twist_mux.yaml')
    twist_mux = Node(
        package="twist_mux",
        executable="twist_mux",
        parameters=[twist_mux_params, {'use_sim_time': True}],
        remappings=[('/cmd_vel_out', '/diff_drive_controller/cmd_vel_unstamped')],
    )

    smc_controller_node = Node(
        package='smc_controller',
        executable='smc_controller',
        name='smc_controller_node',
        output='screen',
        remappings=[('/cmd_vel', '/cmd_vel_unstamped')],
        parameters=[{'use_sim_time': use_sim_time}],
    )

    coordinate_publisher_node = Node(
        package='coordinate_publisher',
        executable='coordinate_publisher',
        name='coordinate_publisher_node',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}],
    )

    line_creator_node = Node(
        package='line_creator',
        executable='line_creator',
        name='line_creator_node',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}],
    )

    robot_controllers = os.path.join(pkg_path, 'config', 'diff_drive_controller.yaml')
    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster'],
    )
    diff_drive_base_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'diff_drive_controller',
            '--param-file',
            robot_controllers,
        ],
    )

    return LaunchDescription([
        DeclareLaunchArgument('use_sim_time', default_value='true', description='Use simulation clock if true'),
        set_env_vars,
        gz_sim,
        robot_state_publisher,
        gz_ros_bridge,
        spawn_robot,
        rviz_node,
        twist_mux,
        smc_controller_node,
        coordinate_publisher_node,
        line_creator_node,
        joint_state_broadcaster_spawner,
        diff_drive_base_controller_spawner,
    ])
