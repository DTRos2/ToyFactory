#include <algorithm>
#include <cmath>
#include <iterator>

#include "fr5_conn.hpp"
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/joint_state.hpp"

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  FRRobot robot;
  if (!fr5::Connect(robot, fr5::ParseIp(argc, argv))) {
    rclcpp::shutdown();
    std::_Exit(1);
  }

  {
    auto node = std::make_shared<rclcpp::Node>("fr5_joint_state_publisher");
    auto publisher =
        node->create_publisher<sensor_msgs::msg::JointState>("/fr5/joint_states", 10);
    sensor_msgs::msg::JointState state;
    state.name = {"j1", "j2", "j3", "j4", "j5", "j6"};
    state.position.resize(state.name.size());
    constexpr double kDegreesToRadians = 0.017453292519943295;
    auto timer = node->create_wall_timer(std::chrono::milliseconds(50), [&] {
      JointPos joints(0, 0, 0, 0, 0, 0);
      const auto result = robot.GetActualJointPosDegree(0, &joints);
      if (result != 0 || !std::all_of(std::begin(joints.jPos), std::end(joints.jPos),
                                    [](double angle) { return std::isfinite(angle); })) {
        RCLCPP_WARN_THROTTLE(node->get_logger(), *node->get_clock(), 2000,
                            "FR5 joint read failed or returned invalid values (code %d)",
                            static_cast<int>(result));
        return;
      }
      state.header.stamp = node->now();
      std::transform(std::begin(joints.jPos), std::end(joints.jPos), state.position.begin(),
                     [](double angle) { return angle * kDegreesToRadians; });
      publisher->publish(state);
    });

    RCLCPP_INFO(node->get_logger(), "Publishing FR5 joint states at 20 Hz");
    rclcpp::spin(node);
  }
  if (rclcpp::ok()) rclcpp::shutdown();
  fr5::Exit(robot, 0);
}
