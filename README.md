# 小八动态指针（xiaoba-cursor）

把 Windows 的全部鼠标指针换成《吉伊卡哇》小八（ハチワレ）主题的多帧动图指针，并带一个可视化控制面板：一套图案、一个尺寸滑杆，网页里看到的和桌面上画的是同一个像素值。

![全套预览](docs/preview.png)

## 特性

- **17 个系统指针全覆盖**：正常选择、帮助、后台运行、忙、精确选择、文本选择、手写、不可用、上下/左右/斜向调整、移动、向上、链接选择、人员、位置
- **全部是 .ani 多帧动画**（3 / 6 / 10 帧），不是静态图
- **尺寸真正联动**：面板滑杆 → 重新生成对应像素的指针文件 → 写注册表 → 强制重载，面板里的 1:1 对照框与桌面指针是同一张图
- **可换图案**：拖入自己的 PNG / GIF / 动图，一键重做全套
- **纯本地**：一个 Python 服务 + 一个单文件 HTML，无外部依赖、不联网

## 安装

需要 Windows 10/11、Python 3.9+。

```powershell
git clone https://github.com/<你的用户名>/xiaoba-cursor.git
cd xiaoba-cursor
pip install -r requirements.txt
python cursor_set.py 96      # 生成 17 个 96px 的 .ani
python cursor_server.py      # 启动本地联动服务（127.0.0.1:8791）
```

然后双击 `启动小八指针.cmd`，会用 Chrome 应用窗口打开控制面板。

想开机即用，就为 `启动小八指针.cmd` 建一个桌面快捷方式（图标用 `assets/xiaoba.ico`）。

## 使用

- **指针大小**：拖动滑杆，服务端会把数值对齐到合法档位并重做整套指针，同时写 `CursorBaseSize`，桌面立刻生效
- **换一张图案**：把图片拖进面板，点「把这套图案装进 Windows」
- **换回小八**：面板里的「换回小八」按钮，或 `curl http://127.0.0.1:8791/reset -X POST`
- **桌面没变**：点「桌面没变？点这里重载」，会切一次系统默认方案再切回来，强制 Windows 重新读盘

## HTTP 接口

| 方法 | 路径 | 作用 |
| --- | --- | --- |
| GET | `/ping` | 当前尺寸 |
| GET | `/state` | 当前图案与尺寸 |
| GET | `/size?px=96` | 按该尺寸重做并安装全套 |
| GET | `/frame?role=arrow` | 当前尺寸下该状态的首帧 PNG（用于 1:1 对照） |
| GET | `/refresh` | 强制重载光标，不改图案 |
| POST | `/apply` | 用 `data:` / `http` / 本地相对路径的图重做全套 |
| POST | `/reset` | 换回默认小八 |

## 为什么这么实现

Windows 只认 `.cur` / `.ani`，且有两个坑：

1. **Pillow 直接存 `.cur` 是 PNG 压缩条目**，Windows 不识别。这里自己写 BMP（32bpp + AND mask）把多帧打包成 `.ani`。
2. **同名文件被覆盖时，Windows 常按路径命中内存缓存**，不改名就不重新读。所以每个尺寸都落到 `xiaoba_arrow_96.ani` 这样的独立文件名，再配合「切默认方案 → 切回」的硬重载。

尺寸上，指针文件按目标像素直接渲染成单一条目，`CursorBaseSize` 也写同一个值，两处一致，屏幕上就必然是那个像素。

## 目录

```
cursor_set.py      17 个状态的绘制（角色 + 箭头/括号/徽标）
cursor_build.py    .cur/.ani 打包、缩放、素材加载
cursor_server.py   本地服务：尺寸联动、换图、重载
index.html         控制面板（单文件）
cursors/           生成出来的 .ani（可删，重跑即可）
assets/            素材与小八图标
```

## 版权与免责

- 代码以 MIT 协议开源，见 [LICENSE](LICENSE)。
- 角色「小八 / ハチワレ」及 `assets/` 下的角色图片版权归原作者 Nagano 及《吉伊卡哇》版权方所有，**不在 MIT 授权范围内**，仓库仅作个人非商业的同人自用，请勿用于商业用途或再分发素材。介意的话可以只克隆代码，把自己的图丢进 `assets/`。
- 修改注册表项 `HKCU\Control Panel\Cursors` 属于个人配置，脚本已提供 `还原默认指针.ps1` 可一键还原。