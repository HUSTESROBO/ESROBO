<div align="center">

# ESROBO

**移动双臂灵巧手机器人开发平台**

硬件与驱动 · 开发文档 · 机器人模型 · 通信协议

[开发文档](document/README.md) · [设备驱动](src/README.md) · [三种末端模型](model/README.md) · [通信接口](robot_link/README.md) · [应用项目](https://github.com/HUSTESROBO)

</div>

---

ESROBO 是一套集成移动底盘、双七轴机械臂和双五指灵巧手的机器人平台。本仓库提供开发该平台所需的设备驱动、硬件文档、模型和机器人主机通信接口，供遥操作、仿真及后续研究项目复用。主要部署环境为 **Ubuntu 22.04 / ROS 2 Humble**。

平台代码与具体应用分层介绍：先了解机器人、接通设备和通信接口，再选择平台上的项目。本仓库集中维护平台基础资源，遥操作与仿真项目统一从[组织主页](https://github.com/HUSTESROBO)进入。平台来源和内容边界见 [SOURCE.md](SOURCE.md)。

## 机器人平台

| 子系统 | 硬件 | 开发内容 |
| --- | --- | --- |
| 移动底盘 | Ranger Mini 3 | 底盘 ROS 2 接口、CAN 通信和底层 SDK |
| 双臂 | 左右 NERO 七轴机械臂 | 关节控制、状态反馈、URDF 与运动约束 |
| 腕部末端 | [L20Lite、L20、DM-Tac GM 夹爪](model/README.md) | 三套整机 URDF、腕部转接件、同尺度对比图和可旋转的左腕模型 |
| 腰部与头部 | 三轴腰部、RS485 头部舵机 | 关节驱动、设备命名和调试接口 |
| RGB-D 视觉 | Orbbec 头部相机、RealSense 腕部相机 | 图像和深度采集、相机配置 |
| 测距与力觉 | RoboSense 雷达、双六维力传感器 | 点云、力/力矩及设备状态 |

每个设备的源码和说明见 [驱动索引](src/README.md)。整机连接、CAN/串口分配和逐部件操作见 [硬件调试指南](HARDWARE_BRINGUP.md)，厂家手册见 [文档中心](document/README.md)。设备可用范围由具体应用决定；底盘、腰部、头部驱动存在，并不表示所有遥操作项目都接入了全身控制。

## 平台架构

```mermaid
flowchart TB
    A[平台应用：遥操作、仿真及后续研究] --> C[robot_link 客户端与通信协议]
    C <-->|认证 UDP：关节目标与实测反馈| G[机器人主机：网关与执行状态机]
    G --> M[共用模型、轨迹约束与运动检查]
    M --> D[设备适配器 / CAN / ROS 2 驱动]
    D <--> R[ESROBO 机器人]
    V[相机图像服务] --> A
```

应用负责生成目标，机器人主机负责校验与执行。控制和反馈使用 UDP，SSH 用于部署及服务管理，图像走独立通道。机器人端的执行组件按[固定外部版本](robot_link/RUNTIME.md)安装，保留反馈检查和运动约束；网络接纳目标不等于实体已执行到位。

## 基础开发资源

### 设备驱动与硬件接入

[`src/`](src/README.md) 收录机器人 ROS 2 驱动、第三方 SDK 和集成工具，涵盖机械臂、灵巧手、底盘、腰部、头部、相机、雷达与力传感器。驱动索引说明每项源码的职责、对应设备和阅读入口，也区分当前 ESROBO 主线与其他机器人配置。

[`start_can.sh`](start_can.sh) 与 [`99-fixed-can.rules`](99-fixed-can.rules) 提供机器人主机设备命名参考。首次部署按 [逐部件调试指南](HARDWARE_BRINGUP.md)核验各设备，再组合启动；已有总 launch 不作为首次上电入口。

### 文档与机器人模型

[`document/`](document/README.md) 是平台开发文档入口，集中索引整机及厂家 PDF、硬件调试、通信和应用开发资料。

[对比三种末端及装配关系](model/end_effectors/README.md)，可查左右手模型、G 版双板、夹爪 V5.1 转接盘和相机楔座。

独立的机器人模型位于 [`model/`](model/README.md)，包含机械臂与灵巧手的连接关系、关节限位和 mimic 联动。关节命名与零位说明见 [整机 URDF 模型](HARDWARE_BRINGUP.md#整机-urdf-模型)。网络机械臂目标使用 URDF 弧度；物理电机方向和偏置在机器人端处理，手部控制单位与模型角度需按标定转换。

### 机器人通信协议

[`robot_link/`](robot_link/README.md) 为平台应用提供 Python 客户端、UDP 协议和机器人端网关。它将上位机计算与机器人执行分离，支持单臂、单臂带同侧手、仅单手，以及双臂双手端点。

| 内容 | 说明 | 入口 |
| --- | --- | --- |
| 协议与数据约定 | HMAC 认证、独占会话、序号、配置合同、有效期、目标与反馈格式 | [PROTOCOL.md](robot_link/PROTOCOL.md) |
| 客户端 | 接收状态，发送新目标、保持或停止请求 | [client.py](robot_link/esrobo_link/client.py) |
| 执行网关 | 校验输入、保留最新目标、执行状态机和反馈检查 | [gateway.py](robot_link/esrobo_link/gateway.py) |
| 执行流程 | 从网络目标到受限命令、CAN/ROS 下发和实测反馈 | [ROBOT_EXECUTION.md](robot_link/ROBOT_EXECUTION.md) |
| 无硬件接入 | 使用 mock 网关检查协议与客户端连接 | [通信快速开始](robot_link/README.md#先做无硬件通信检查) |

默认控制端口为 **UDP 16000**，设计控制周期为 **50 Hz**，不作硬实时保证。HMAC 提供认证和完整性；双侧硬件按顺序发送，不具有原子同步保证。当前双臂自动准备／回零未开放，完整双臂互碰扫掠检查尚未实现。

## 开始开发

| 你的目标 | 阅读顺序 |
| --- | --- |
| 了解或搭建 ESROBO | [硬件与手册](document/README.md) → [逐部件调试](HARDWARE_BRINGUP.md) → [驱动索引](src/README.md) |
| 在平台上实现新控制程序 | [通信模块](robot_link/README.md) → [协议](robot_link/PROTOCOL.md) → [执行行为](robot_link/ROBOT_EXECUTION.md) → mock 端点联调 |

机器人驱动使用 ROS 2 工作空间，通信客户端和本机应用是独立 Python 包。安装方式以各模块 README 为准；只克隆源码不能替代 SDK、模型资产、环境与设备准备。

应用项目及其运行方法见 [HUSTESROBO 组织主页](https://github.com/HUSTESROBO)。

### 当前目录与项目边界

```text
esrobo/
├── README.md                平台总览、开发入口与应用导航
├── HARDWARE_BRINGUP.md      逐部件硬件接入和调试
├── src/                     ROS 2 设备驱动与第三方 SDK
├── document/                文档索引与厂家手册
├── robot_link/              通信协议、客户端和机器人执行网关
├── model/                   独立整机 URDF、视觉／碰撞网格和来源清单
├── SOURCE.md                平台快照来源、依赖版本与整理记录
├── start_can.sh             CAN 初始化参考
└── 99-fixed-can.rules       设备命名参考
```

本仓库不包含遥操作采集、IK、控制台或旧单机程序。`robot_link` 的客户端与 mock 网关可独立使用；真实硬件后端使用外部固定版本的执行组件，安装方式见 [RUNTIME.md](robot_link/RUNTIME.md)。

## 开发与验证

修改设备接口、配置或通信行为时，同步更新对应文档并记录验证范围。保持两端协议、关节语义、配置和模型版本一致。历史现场记录、软件测试与本次实机验收分开说明。

第三方驱动、SDK 和模型沿用各目录的来源与许可说明。本机密钥、标定、环境、活动日志及部署备份不作为平台发布内容。
