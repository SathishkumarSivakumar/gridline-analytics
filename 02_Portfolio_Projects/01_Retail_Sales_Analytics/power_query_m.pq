// Project 1: Power Query M script for fact_sales (Update FolderPath if moved)
let
    FolderPath = "C:\Users\SATHISHKUMAR\.gemini\antigravity\scratch\ai-bi-freelance-hq\02_Portfolio_Projects\01_Retail_Sales_Analytics\data\",
    Source = Csv.Document(File.Contents(FolderPath & "fact_sales.csv"),[Delimiter=",", Columns=13, Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders,{
        {"order_id", type text}, {"order_date", type date}, {"store_id", type text},
        {"product_id", type text}, {"customer_id", type text}, {"quantity", Int64.Type},
        {"unit_price_usd", type number}, {"discount_pct", type number},
        {"gross_sales_usd", type number}, {"net_sales_usd", type number},
        {"total_cost_usd", type number}, {"profit_usd", type number}, {"is_returned", Int64.Type}
    })
in
    ChangedTypes
