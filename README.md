# ledger-skill

一个记账 skill：把小票、付款截图或电子账单发给 agent，它会读出这笔消费的**日期、时间、类别、金额、币种、商户、物品、付款方式**，写进一张 CSV 记账表。

```
expense-entry/
  SKILL.md                 给 agent 的说明：怎么从图上读字段、什么情况怎么记
  scripts/add_expense.py   写入脚本：校验字段、查重、追加到 CSV（只用 Python 标准库）
```

## 使用

1. 把 `expense-entry/` 放进你的 agent 的 skills 目录。
2. 给 agent 发一张小票 / 付款截图 / 账单，说「记一下」。
3. 记账表默认是当前目录的 `expenses.csv`，可以用环境变量 `EXPENSE_CSV` 指定位置。

类别固定十类：饮食 / 日用 / 服饰 / 交通 / 娱乐 / 健康 / 居住 / 工作 / 订阅 / 其他。

## 记账表格式

```
date,time,category,amount,currency,merchant,item,payment,source,note
2026-11-20,12:35,饮食,48.50,HKD,XX 茶餐厅,午餐,Visa 1234,小票,
```

UTF-8（带 BOM，Excel / Numbers 直接打开不乱码）。

## License

MIT
