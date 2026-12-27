# Gravida

[English](README.md)

模擬市民 4 的妊娠玩法 mod。版本 1.0.0，在遊戲版本 1.130.87（PC）上製作和測試。

## 功能

- **不同父親的多胞胎**：孕早期再嘿咻，有機會多懷一胎，對象可以是同一人或別人。每胎各有父親、胎齡、大小和種族，最後一起出生。
- **合理的孕肚**：形狀更圓，胎數越多越大，也會跟著胎兒的成長狀況變化。
- **安胎和傷胎**：飲食、睡眠、喝酒、體力負擔和環境都會影響每一胎。吸血鬼、狼人、人魚、魔法師、外星人、仙子的寶寶各有需求，雙胞胎的需求還可能相反。
- **有結果**：寶寶可能生來健壯、瘦弱或早產。養得差可能提早生，養得好可能晚一點生。
- **用心情代替面板**：母親的心情會暗示胎兒的狀況，並寫出原因。
- **胸部和臀部**會隨孕期變化，產後慢慢消退。乳製品和哺乳會讓胸部再大一點。女狼人的狼形也有胸部。
- **什麼都不禁止**：孕婦能做其他市民能做的事，分娩中也一樣。

只適用成年以上的市民，青少年完全排除，寵物不受影響。不需要任何資料片。文字有英文和繁體中文；簡體中文會顯示繁體，其他語言顯示英文。

## 安裝

1. 先備份存檔（`文件/Electronic Arts/The Sims 4/saves`）。
2. 移除功能重複的 mod，見[相容性](#相容性)。
3. 從 [Releases](https://github.com/Liuuuu54/sims4-gravida/releases) 下載 `Gravida_1.0.0.zip` 並解壓縮。
4. 把 `Gravida` 資料夾放進 `文件/Electronic Arts/The Sims 4/Mods`。不要再多包一層，腳本放在兩層以上的資料夾裡，遊戲不會載入。
5. 在遊戲選項的「其他」裡，開啟自訂內容與 mod，以及腳本 mod，然後重新啟動遊戲。

放好後應該是這樣：

```
Mods/Gravida/Gravida.ts4script        主程式
Mods/Gravida/Gravida_Tuning.package   出生特徵、心情和文字
Mods/Gravida/Gravida_Body.package     孕肚、胸部和臀部的形狀
```

三個檔案都要裝。`Optional/Gravida_WolfMesh.package` 是選配，讓女狼人裸身狼形的胸部更圓。它需要狼人資料片，不能和其他替換這個身體的 mod 一起用。想要的話，放進同一個資料夾。

想確認有沒有生效，按 Ctrl+Shift+C 開啟作弊碼視窗，輸入 `gravida.status`。

**更新**：換掉這三個檔案，保留 `gravida_settings.json`。

**移除**：刪掉整個資料夾。存檔仍可讀取，懷孕中的母親也能生產，但額外的胎兒會消失。最好等最後一次生產後約五個模擬日，身材恢復了再移除。

## 設定

第一次載入家庭時，mod 旁邊會產生 `gravida_settings.json`。用記事本打開，修改 `true`（開）或 `false`（關），再重新啟動遊戲。

| 設定 | 預設 | 說明 |
|---|---|---|
| `pregnancy_loss` | `false` | 長期嚴重傷胎可能流產，之前一定會先出現警告心情 |
| `premature_births` | `true` | 傷胎嚴重時可能早產 |
| `overdue_births` | `true` | 養得好的胎兒可能晚幾個小時出生 |
| `wolf_form_chest` | `true` | 女狼人的狼形有胸部 |

前兩項關閉時，也會擋下 Pandasama 生產 mod 的同類事件。

## 相容性

| Mod | |
|---|---|
| MC Command Center | 可以一起用，會採用它的懷孕機率 |
| WickedWhims | 可以一起用，它自己的懷孕判定也能多懷一胎 |
| Pandasama Childbirth | 可以一起用，生產、醫院和育嬰由它負責 |
| Pregnancy In Motion | 一起載入和生產都沒有錯誤 |
| Responsible Pregnancy | 一起載入和生產都沒有錯誤，兩邊各自判定孕期狀況 |
| `sims4me_pregnantsimscandomore` | 請移除，Gravida 已包含這個功能 |
| Gradual Pregnancy Bump Changes 和其他修改孕肚的 mod | 請移除，兩邊改的是同一個東西 |

## 已知限制

- 各階段都在遊戲裡測過，部分是用測試指令觸發。還沒有從頭到尾一口氣玩完一次懷孕。
- WickedWhims 是直接呼叫它的懷孕判定來測的，沒有實際跑過場景。
- 四胞胎出生正常，五胞胎和六胞胎沒試過。
- 家庭人數已滿時，不會再多懷一胎。
- 沒裝選配檔時，狼形胸部看起來有點稜角。
- 遊戲更新可能讓腳本 mod 失效。更新後請先移除，確認沒問題再放回去。

有問題請到 [Issues](https://github.com/Liuuuu54/sims4-gravida/issues) 回報，附上遊戲版本、其他 mod、`gravida.status` 的內容，以及 `lastException` 檔案（如果有）。

## 開發

設計和後續計畫見 [docs/PLAN.zh-TW.md](docs/PLAN.zh-TW.md)，更新內容見 [CHANGELOG.md](CHANGELOG.md)。下一版 1.1 會讓各種族的孕期玩起來不一樣。

授權：[Apache 2.0](LICENSE)。本 mod 與 Electronic Arts 無關，也未經其認可。
