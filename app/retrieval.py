from app.catalog import load_catalog





def search_catalog(query: str, limit: int = 10):
    catalog = load_catalog()
    query_lower = query.lower()

    priority_map = {
        "java": ["Core Java (Advanced Level) (New)"],
        "spring": ["Spring (New)"],
        "sql": ["SQL (New)", "Automata - SQL (New)"],
        "aws": ["Amazon Web Services (AWS) Development (New)"],
        "docker": ["Docker (New)"],
        "cognitive": ["SHL Verify Interactive G+"],
        "personality": ["Occupational Personality Questionnaire OPQ32r"],
        "opq": ["Occupational Personality Questionnaire OPQ32r"],
        "statistics": ["Basic Statistics (New)"],
        "accounting": ["Financial Accounting (New)"],
        "graduate": ["Graduate Scenarios", "SHL Verify Interactive G+"],
        "contact center": ["Contact Center Call Simulation (New)", "Customer Service Phone Simulation"],
        "safety": ["Dependability and Safety Instrument (DSI)", "Workplace Health and Safety (New)"],
        "hipaa": ["HIPAA (Security)"],
        "medical": ["Medical Terminology (New)"],
        "excel": ["MS Excel (New)", "Microsoft Excel 365 (New)"],
        "word": ["MS Word (New)", "Microsoft Word 365 (New)"],
    }

    selected = []
    selected_urls = set()

    def add_by_name(product_name):
        for item in catalog:
            if item.get("name", "").strip().lower() == product_name.strip().lower():
                if item["url"] not in selected_urls:
                    selected.append(item)
                    selected_urls.add(item["url"])
                return

    # 1. Add high-confidence mapped products first
    for trigger, product_names in priority_map.items():
        if trigger in query_lower:
            for product_name in product_names:
                add_by_name(product_name)

    # 2. Add conservative exact name/keyword matches only
    scored = []

    for item in catalog:
        if item["url"] in selected_urls:
            continue

        score = 0
        name = item.get("name", "").lower()
        keywords = item.get("keywords", [])

        for keyword in keywords:
            keyword = keyword.lower().strip()
            if len(keyword) > 3 and keyword in query_lower:
                score += 5

        if name in query_lower:
            score += 10

        if score >= 10:
            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)

    for score, item in scored:
        if item["url"] not in selected_urls:
            selected.append(item)
            selected_urls.add(item["url"])

           
    if "senior" in query_lower or "advanced" in query_lower:
        selected = [
            item for item in selected
            if "entry level" not in item.get("name", "").lower()
        ]

            # Prefer direct SQL knowledge test over Automata SQL unless automata/coding is requested
    has_sql_new = any(item.get("name") == "SQL (New)" for item in selected)

    if has_sql_new and "automata" not in query_lower and "coding" not in query_lower:
        selected = [
            item for item in selected
            if item.get("name") != "Automata - SQL (New)"
        ]

    return selected[:limit]