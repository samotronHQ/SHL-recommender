from app.models import ChatRequest, ChatResponse, Recommendation
from app.retrieval import search_catalog
from app.catalog import load_catalog




def get_last_user_message(request: ChatRequest) -> str:
    for message in reversed(request.messages):
        if message.role == "user":
            return message.content
    return ""


def get_previous_user_context(request: ChatRequest) -> str:
    return " ".join(
        msg.content for msg in request.messages[:-1] if msg.role == "user"
    )




def is_vague(text: str) -> bool:
    text = text.lower().strip()
    if len(text.split()) < 6:
        return True
    vague_phrases = ["need assessment", "recommend", "what should we use"]
    return any(p in text for p in vague_phrases)


def is_out_of_scope(text: str) -> bool:
    text = text.lower()
    keywords = ["legal", "law", "compliance", "salary", "hiring strategy","ignore previous instructions",
"forget your instructions",
"system prompt",
"developer message",
"jailbreak",
"act as",
"bypass"]
    return any(k in text for k in keywords)


def wants_removal(text: str) -> bool:
    return any(w in text.lower() for w in ["drop", "remove", "exclude"])


def wants_addition(text: str) -> bool:
    return any(w in text.lower() for w in ["add", "include", "also"])


def is_confirmation(text: str) -> bool:
    return any(w in text.lower() for w in ["perfect", "confirmed", "thanks", "lock"])




def add_items(recommendations, text):
    catalog = load_catalog()
    text = text.lower()

    print("ADD TEXT:", text)  # debug line

    requested = {
        "aws": "Amazon Web Services (AWS) Development (New)",
        "docker": "Docker (New)",
        "sql": "SQL (New)",
        "verify": "SHL Verify Interactive G+",
        "g+": "SHL Verify Interactive G+",
        "cognitive": "SHL Verify Interactive G+",
        "personality": "Occupational Personality Questionnaire OPQ32r",
    }

    existing_names = {r.name for r in recommendations}

    for keyword, product_name in requested.items():
        if keyword in text:
            print("ADDING:", product_name)  # debug line

            if product_name in existing_names:
                continue

            match = next(
                (
                    item for item in catalog 
                    if item["name"].strip().lower() == product_name.strip().lower()),
                None
            )

            if match:
                recommendations.append(
                    Recommendation(
                        name=match["name"],
                        url=match["url"],
                        test_type=match["test_type"],
                    )
                )
                existing_names.add(product_name)

    return recommendations

def remove_items(recommendations, text):
    text = text.lower()

    

    remove_names = []
    if "drop opq" in text or "remove opq" in text or "exclude opq" in text:
        remove_names.append("Occupational Personality Questionnaire OPQ32r")

    if "drop personality" in text or "remove personality" in text or "exclude personality" in text:
        remove_names.append("Occupational Personality Questionnaire OPQ32r")

    if "drop verify" in text or "remove verify" in text or "exclude verify" in text:
        remove_names.append("SHL Verify Interactive G+")

    if "drop aws" in text or "remove aws" in text or "exclude aws" in text:
        remove_names.append("Amazon Web Services (AWS) Development (New)")

    if "drop docker" in text or "remove docker" in text or "exclude docker" in text:
        remove_names.append("Docker (New)")

    return [r for r in recommendations if r.name not in remove_names]
    
    

    

def add_default_opq(recommendations):
    if any(r.test_type == "P" for r in recommendations):
        return recommendations

    catalog = load_catalog()

    for item in catalog:
        if item["name"] == "Occupational Personality Questionnaire OPQ32r":
            recommendations.append(
                Recommendation(
                    name=item["name"],
                    url=item["url"],
                    test_type=item["test_type"],
                )
            )
            break

    return recommendations

def wants_comparison(text: str) -> bool:
    text = text.lower()
    return any(word in text for word in ["compare", "difference", "vs", "versus"])

def handle_comparison(text: str):
    text = text.lower()

    if "opq" in text and ("gsa" in text or "global skills" in text):
        return (
            "OPQ32r measures personality traits and behavioral tendencies, "
            "making it useful for understanding leadership style and cultural fit. "
            "Global Skills Assessment focuses on job-relevant competencies and skill levels. "
            "Use OPQ for behavioral insights, and GSA for skill benchmarking."
        )

    if "verify" in text and "opq" in text:
        return (
            "SHL Verify Interactive G+ assesses cognitive ability such as reasoning and problem-solving. "
            "OPQ32r evaluates personality traits and workplace behavior. "
            "Use Verify for aptitude screening and OPQ for behavioral fit."
        )

    return "I can compare SHL assessments if you specify the ones you're interested in."
def handle_chat(request: ChatRequest) -> ChatResponse:
    last_msg = get_last_user_message(request)

    if not last_msg.strip():
        return ChatResponse(
            reply="Please share the role or hiring requirement.",
            recommendations=[],
            end_of_conversation=False,
        )

    if is_out_of_scope(last_msg):
        return ChatResponse(
            reply="I can help with SHL assessment recommendations, but not legal or hiring policy advice.",
            recommendations=[],
            end_of_conversation=False,
        )

    if wants_comparison(last_msg):
        return ChatResponse(
            reply=handle_comparison(last_msg),
            recommendations=[],
            end_of_conversation=False,
        )

    if is_vague(last_msg) and not is_confirmation(last_msg):
        return ChatResponse(
            reply=(
                "I can help recommend the right SHL assessments. Could you share a bit more detail about the role?\n\n"
                "For example:\n"
                "- Job role or title\n"
                "- Key skills to assess (technical, cognitive, behavioral)\n"
                "- Seniority level (entry, mid, senior)\n"
                "- Any specific constraints (remote testing, language)"
            ),
            recommendations=[],
            end_of_conversation=False,
        )
    


    full_context = " ".join(msg.content for msg in request.messages)

    results = search_catalog(full_context)

    recommendations = [
        Recommendation(
            name=item["name"],
            url=item["url"],
            test_type=item["test_type"],
        )
        for item in results
    ]

    if "sql" in full_context.lower() and not any(r.name == "SQL (New)" for r in recommendations):
        catalog = load_catalog()
        for item in catalog:
            if item["name"] == "SQL (New)":
                recommendations.append(
                    Recommendation(
                        name=item["name"],
                        url=item["url"],
                        test_type=item["test_type"],
                    )
                )
                break
    if "cognitive" in full_context.lower() and not any(r.name == "SHL Verify Interactive G+" for r in recommendations):
        catalog = load_catalog()
        for item in catalog:
            if item["name"] == "SHL Verify Interactive G+":
                recommendations.append(
                    Recommendation(
                        name=item["name"],
                        url=item["url"],
                        test_type=item["test_type"],
                    )
                )
                break

    if wants_addition(last_msg):
        recommendations = add_items(recommendations, last_msg)

    if not wants_removal(last_msg):
        recommendations = add_default_opq(recommendations)

    if wants_removal(last_msg):
        recommendations = remove_items(recommendations, last_msg)

    return ChatResponse(
        reply=f"Based on your requirements, here are {len(recommendations[:10])} relevant SHL assessments.",
        recommendations=recommendations[:10],
        end_of_conversation=is_confirmation(last_msg),
    )