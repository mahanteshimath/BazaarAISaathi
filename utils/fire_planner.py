from utils.perplexity_client import ask

def generate_fire_plan(
    age, salary, years, essentials, non_essentials, savings_pct,
    investment_types, side_income, skills, api_key,
    marital_status=None, kids=None
):
    """
    Generate a FIRE plan using the provided user inputs and an external API.
    """
    prompt = (
        f"Create a detailed plan for achieving financial independence within a {years}-year timeframe "
        f"for a {age}-year-old earning {salary} rupees per month. "
        f"The plan should include specific savings goals, investment strategies ({investment_types}), and potential side income sources ({side_income}). "
        f"Provide a clear breakdown of monthly expenses (essentials: {essentials}, non-essentials: {non_essentials}), "
        f"recommended savings percentage ({savings_pct}%), and types of investments to consider. "
        f"Additionally, outline any skills ({skills}) that could be developed to increase earning potential over this period. "
        f"Consider inflation and cost of living increases during the next {years} years."
    )
    # Add marital status and kids to prompt if provided
    if marital_status is not None:
        prompt += f" The user is {marital_status.lower()}."
    if kids is not None and int(kids) > 0:
        prompt += f" The user has {kids} kid(s). Please consider family needs in the plan."
    return ask(
        prompt,
        api_key,
        system="You are a 30+ years financial planning expert, Helping  client to achive Financial Independence Retire Early with detailed plan.",
    )
