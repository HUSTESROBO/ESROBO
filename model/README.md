# ESROBO 整机模型

三种配置共用底盘、腰部、头部和 NERO 双臂。下图按相同比例展示左腕，观察方向分别调整，以便看清不同的转接结构。默认整机仍为 **L20Lite**。

![从左至右为 L20Lite、L20 与 DM-Tac GM 夹爪](end_effectors/comparison.png)

| 旋转查看左腕 | 腕部结构 | 整机 URDF |
| --- | --- | --- |
| [L20Lite](previews/l20lite.stl) | 原套筒与灵巧手 | [原始整机](esrobo_waist_with_head/urdf/esrobo_waist_with_head.urdf) |
| [L20](previews/l20_g.stl) | G1 五孔板、G2 手端板与实验室现用手 | [双手整机](esrobo_waist_with_head/urdf/esrobo_l20_g.urdf) |
| [DM-Tac GM](previews/dm_tac_v51.stl) | V5.1 的 A1、A2、C15，标准法兰与张开夹爪 | [双爪整机](esrobo_waist_with_head/urdf/esrobo_dm_tac_v51.urdf) |

点击第一列在 GitHub 内旋转预览。预览从整机零位导出，网格已减面，仅用于查看。另有[原 L20Lite 在线查看器](https://hustesrobo-model-viewer.abloom-kite-0335.chatgpt.site)。

**模型来源**　L20 沿用实验室名称，文件内部名为 G20。DM-Tac GM 保留总成自带的两只指端，单颗 X 传感器另列。详见[型号核对、夹爪 STEP 说明与转接件索引](end_effectors/README.md)。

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
- 模型用于外形查阅和装配对照。腕部惯量、碰撞包络、工具中心点和相机外参未经实机标定。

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
