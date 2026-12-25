# ESROBO 整机模型

按腕部末端选择一份整机 URDF。三份共用底盘、腰部、头部与 NERO 双臂。原 L10 保持默认，选择其他文件不会切换驱动或控制参数。

![三种左腕零位，同一比例，视角分别调整](end_effectors/comparison.png)

**旋转查看左腕**　[L10](previews/l10.stl) · [实验室 L20](previews/l20_g.stl) · [夹爪 V5.1](previews/dm_tac_v51.stl)

预览从各整机的左腕零位导出，已减面并调整观察方向，仅用于外形对比。制造和碰撞检查请勿使用预览文件。

| 末端 | 整机 URDF | 单侧末端与腕部 | 整机独立关节 / 联动关节 |
| --- | --- | --- | --- |
| L10 · 原配置 | [esrobo_waist_with_head.urdf](esrobo_waist_with_head/urdf/esrobo_waist_with_head.urdf) | L20Lite 网格，原套筒，每手 10 个独立关节 | 39 / 20 |
| L20 · 实验室 G 版 | [esrobo_l20_g.urdf](esrobo_waist_with_head/urdf/esrobo_l20_g.urdf) | G1 五孔板、G2 手端板，每手 16 个独立关节 | 51 / 10 |
| 戴盟 DM-Tac · V5.1 | [esrobo_dm_tac_v51.urdf](esrobo_waist_with_head/urdf/esrobo_dm_tac_v51.urdf) | A1、A2、C15 和简化法兰、夹爪，固定张开 | 19 / 0 |

**选型提示**　L20 是实验室资料夹的名称。包内手模型叫 G20，44 个网格与厂商 L25 完全相同，拇指安装角沿用实验室版本。夹爪可从本地 GM 和法兰 STEP 生成详细外形。参阅[末端索引、型号核对与装配方向](end_effectors/README.md)。

[在线交互查看器](https://hustesrobo-model-viewer.abloom-kite-0335.chatgpt.site)单独维护，展示原 L10。新增模型请使用上表中的 URDF。整机独立关节数按非固定、非 mimic 关节统计，不能直接当作控制通道数。

## 获取和检查

在仓库根目录执行，使用 Python 3.10 或更新版本。除三份轻量预览外，模型网格和 STEP 使用 Git LFS，只有小型指针文件时无法完整加载。

```bash
git lfs install
git lfs pull
python3 model/verify_model.py
python3 model/build_variants.py --check
python3 model/verify_variants.py
(cd model/end_effectors && sha256sum -c SHA256SUMS)
```

- [SOURCE.json](esrobo_waist_with_head/SOURCE.json) 保留原版 URDF、70 个网格与来源记录。原模型来自平台快照，网格来自 SaluteYan/Dual-arm-teleoperation，61 个碰撞网格与其固定版本清单一致。
- [VARIANTS.json](esrobo_waist_with_head/VARIANTS.json) 记录三种入口及新增资源的大小与哈希。检查覆盖腕部坐标、单位、左右手引用、手指联动、网格分割和关节树。省略 `--check` 时，生成器会重写两份派生整机 URDF。
- 新版适合装配查阅和运动学研究。腕部惯量、碰撞包络、工具中心点和相机外参没有实机标定，原来的十通道手部控制不能直接套用。

可选的[预览生成脚本](build_previews.py)使用 NumPy、SciPy、trimesh 5.2.6 和 fast-simplification 0.1.13。两款手部预览基于 [LinkerHand 网格](esrobo_waist_with_head/licenses/LinkerHand-Apache-2.0.txt)。

## ROS 2 资源包

`esrobo_waist_with_head/` 是只安装资源的 ament 包。加载 ROS 2 Humble 环境后，在仓库根目录执行以下命令。按需替换最后一行中的 URDF 文件名。

```bash
colcon build --base-paths model --packages-select esrobo_waist_with_head
source install/setup.bash
share="$(ros2 pkg prefix esrobo_waist_with_head)/share/esrobo_waist_with_head"
python3 model/verify_variants.py "$share"
ls "$share/urdf/esrobo_l20_g.urdf"
```

网格通过 `package://esrobo_waist_with_head/meshes/...` 解析。选择整机模型时需保留整个资源包。单独下载 URDF 只能看到结构描述。
