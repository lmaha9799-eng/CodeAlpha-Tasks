from chatbot.matcher import get_best_match

def get_response(user_input):
    if not user_input.strip():
        return "Please enter a question.", None, None

    response, score, source = get_best_match(user_input)
    return response, score, source