# 腕部末端与转接件

[三种整机 URDF 对照](../README.md) · [原模型来源](../esrobo_waist_with_head/SOURCE.json) · [派生模型清单](../esrobo_waist_with_head/VARIANTS.json)

## 先认腕端

三套模型的共同父节点为 `leftSensor_link` 与 `rightSensor_link`。原 L20Lite 把腕部支架、相机、六维力传感器、旧盘和套筒合并为同一网格。如果只换手掌，旧套筒会穿进新转接件。两个派生模型都移除了旧盘和套筒，保留两腕各自的传感器及支架，将相机拆为独立部件。

| 在找什么 | 入口 | 使用范围 |
| --- | --- | --- |
| 原手与套筒 | [L20Lite 整机](../esrobo_waist_with_head/urdf/esrobo_waist_with_head.urdf) · [手部网格](../esrobo_waist_with_head/meshes/linkerhand_l20lite/) | 保留原有节点和关节名 |
| 新手与双板 | [L20 整机](../esrobo_waist_with_head/urdf/esrobo_l20_g.urdf) · [左手](../esrobo_waist_with_head/urdf/lab_g20_left.urdf) · [右手](../esrobo_waist_with_head/urdf/lab_g20_right.urdf) | 单手 URDF 与整机使用同一组网格 |
| G 版 CAD | [G1](g/G1_sensor.step) · [G2](g/G2_hand.step) · [双板组合](g/G_assembly.step) · [STL](../esrobo_waist_with_head/meshes/variants/l20_g/) | G1 靠传感器，G2 靠手掌，组合 STEP 只含两板 |
| 夹爪与相机 | [V5.1 整机](../esrobo_waist_with_head/urdf/esrobo_dm_tac_v51.urdf) · [装配姿态网格](../esrobo_waist_with_head/meshes/variants/dm_tac_v51/) | GM 与标准法兰来自 STEP 的展示网格，A1、A2 和 C15 使用设计网格 |
| V5.1 CAD | [A1](dm_tac_v51/A1.step) · [A2](dm_tac_v51/A2.step) · [C15](dm_tac_v51/C15.step) · [转接组合](dm_tac_v51/V51_plates.step) | 组合 STEP 包含转接件和部分五金，未含整爪 |
| V5.1 打印姿态 | [四件 STL](dm_tac_v51/print/) · [推片 STEP](dm_tac_v51/PUSH.step) | PUSH 是送螺母的工具，不装在机器人上。打印姿态不能用于直接叠加装配 |

## 夹爪的三份源文件

[旋转查看装好夹爪的左腕](../previews/dm_tac_v51.stl) · [GM 展示网格](../esrobo_waist_with_head/meshes/variants/dm_tac_v51/gm_open.stl) · [标准法兰网格](../esrobo_waist_with_head/meshes/variants/dm_tac_v51/F.stl)

| 本地源文件 | 几何核对 | 装配选择 |
| --- | --- | --- |
| `DM-Tac+GM+(1).STEP` | 张开总成，含机身、连杆、两只约 35 mm 宽的指端和一件法兰 | 保留 GM 的原始张开姿态和指端，移除总成自带的法兰 |
| `DM-Tac+X标准法兰_v1.0.STEP` | 93 × 67 × 18.2 mm，与内置法兰外包尺寸一致，侧耳倒角略有差别 | 每腕只装一件独立标准法兰，贴合面位于工具面向前 20 mm 处 |
| `DM-Tac-X.stp` | 单颗传感器约 24 × 22.05 × 41 mm，缺配套指座装配关系 | 单列供比对，未叠加到 GM 上。当前模型不能代表已核准的 G-X 整爪 |

从 GM 的 85 个壳体中选取 40 个主要外观部件，保留连杆、指端和可见紧固件。展示网格顶点取整到 0.1 mm 网格，未附原始 STEP。详细模型的指面间距约 94.71 mm，法兰贴合面至指端最远处约 222.07 mm。二者均为该张开姿态的几何读数，不能用作行程标定。数据转换示例里的 HU_D04 夹爪属于另一套装配，未并入此模型。

## 资料中的手型名称

[厂商手型索引](https://github.com/linker-bot/linkerhand-urdf/blob/49f26021b0a91ff5c33150df22970c07bb548672/README.md)与整机原版一致，原有 42 个手部 STL 均匹配上游 L20Lite。实验室新资料目录为 L20，文件名含 G20，右手内部名称含 L25NS。对比同一提交的 Git blob 后得到以下结果。

- 新手 44 个 STL 全部匹配 [L25](https://github.com/linker-bot/linkerhand-urdf/tree/49f26021b0a91ff5c33150df22970c07bb548672/L25)，与 [L20](https://github.com/linker-bot/linkerhand-urdf/tree/49f26021b0a91ff5c33150df22970c07bb548672/L20) 匹配 0 个。对比证据见 [hand_evidence.json](g/hand_evidence.json)。这项比对只能识别几何来源，不能识别实物铭牌。
- 相比上游 L25，实验室版的机器人名和拇指前三个 CMC 关节安装角不同。保留这些差异和左右手各自的限位、联动系数。仓库改写网格路径，整机追加 `left_l20_` 或 `right_l20_` 前缀，避免左右手关节重名。保留 [LinkerHand 许可](../esrobo_waist_with_head/licenses/LinkerHand-Apache-2.0.txt)。
- L20Lite 每手 20 个活动关节，其中 10 个由其他关节带动。L20 每手 21 个活动关节，其中 5 个联动。左右拇指的末节联动系数分别为 1.02 与 1.03。未导入设备标定表或电机映射。

## 装配坐标与限制

整机 URDF 用米和弧度。腕座、相机及手网格用米。G1、G2、V5.1 转接件、法兰与夹爪网格用毫米，在 URDF 中统一缩放 0.001。

| 部分 | 模型约定 |
| --- | --- |
| 工具面 | 新版每侧 `*_tool_face` 位于传感器输出面中心，+X 朝相机，+Z 朝工具。相对 Sensor_link 的 XYZ 为 (−0.121516, −49.999853, 0) mm，RPY 为 (π/2, −0.001636, −0.002430) rad，取自旧网格孔阵拟合 |
| G1 和 G2 | G1 相对工具面绕 Z 转 −90°，U 槽朝相机侧。G1 厚 13.2 mm。G2 从打印姿态绕 X 翻转 180°，其基准移到 G1 的 Z = 23 mm，两板内侧自然对合 |
| 手掌 | 左右手掌分别挂到 G1 的 Z = 23 mm，手掌轴与 G1 对齐，不跟随 G2 翻面。相对旧手约转 90°。四孔对称，实际出线和掌向仍需对照实物 |
| A1、A2 和双耳法兰 | A1 接腕端，A2 为平口版，中心厚 5.7 mm。装配网格共享工具面原点，保持各自的轴向偏移，不再逐层加厚度 |
| C15 | 原相机支架保留。相机绕工具面 Y 轴转 −15°，将参考点 (92.5, 0, −30) 移至 (92.5, −10, −21) mm。该坐标描述外壳位置，未定义光学中心 |
| 张开夹爪 | 开合方向沿工具面 ±Y，静态外形仅用于查看。没有厂家开合运动学、触觉坐标或精确 TCP。不能用 GM 参考确认 G-X 的指端尺寸 |

原始腕部 STL 的三角面编号从零开始。左侧移除区间 [0,3274) 和 [19084,20328)，右侧移除 [0,4518)，两侧另提取 [20328,22008) 作为相机，转换到工具面坐标。该分割只适用于 [原清单](../esrobo_waist_with_head/SOURCE.json) 中的精确文件。剩余左、右腕座分别有 17,478 和 15,810 个三角面。移除原组合体的过期惯量，未给新增部件虚构质量。夹爪固定关节只表示张开外形。

## 从本地 STEP 恢复 GM 详细外形

仓库已包含 GM 张开姿态和标准法兰的轻量展示网格。如需查看高分辨率模型，可在独立 Python 环境中使用原版 GM 与标准法兰 STEP 运行[导入程序](../import_dm_tac.py)。它只接受匹配的源文件哈希，检查 85 个壳体、装配方向与尺寸，以独立法兰替换 GM 的内置法兰。以下命令在仓库根目录执行。

```bash
python3 -m pip install cadquery-ocp-novtk==7.9.3.1.1 trimesh==5.2.6 numpy scipy
python3 model/import_dm_tac.py '/path/to/DM-Tac+GM+(1).STEP' '/path/to/DM-Tac+X标准法兰_v1.0.STEP'
python3 model/verify_variants.py
```

本地输出在包内的 `urdf/esrobo_dm_tac_v51_local.urdf` 和 `meshes/local_dm_tac/`。重新构建资源包后即可加载。它们已加入 Git 忽略清单，不覆盖公开版。网格是三角化显示结果，不能作为精密加工依据。

如需复现展示网格，可在导入命令末尾添加 `--display-out 新目录`。程序会在指定的新目录中写入 `gm_open.stl` 和 `F.stl`，不会修改整机模型。

## 现场核对项

G1 只占用原六等分孔阵的五孔。五孔夹紧与传感器测量偏差尚未通过厂家确认。V5.1 需要腕销低于配合平面。若按含头 M6×12 估算，黑色沉头钉名义只穿出普通 M6 螺母约 0.2 mm，实际长度和有效啮合仍应核实。这里的 CAD、网格和校验均用于模型查阅，未验证承载和动态避碰。
