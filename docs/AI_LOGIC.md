# AI Logic

## Current approach

The app uses a rule-based adaptive algorithm rather than a trained ML model. That makes the behavior easy to explain, test, and document.

## Inputs used

- Student
- Quiz
- Last 5 responses in that quiz
- Whether each response was correct
- Time spent per response

## Adaptation rule

For each student and quiz pair:

1. Read the most recent 5 answers
2. Compute:

```text
success_rate = correct_recent_answers / recent_answers * 100
```

3. Select the next difficulty:

```text
if success_rate >= 80:
    next_level = min(current_level + 1, 3)
elif success_rate < 50:
    next_level = max(current_level - 1, 1)
else:
    next_level = current_level
```

## Difficulty levels

- `1`: Easy
- `2`: Medium
- `3`: Hard

## Tracking stored in the database

The `DifficultyTracking` model stores:

- current difficulty level
- recent success rate
- average time spent
- total responses
- total correct responses
- last update timestamp

## Why this is useful

- Keeps weak learners from being overwhelmed
- Prevents strong learners from being under-challenged
- Produces interpretable analytics for teachers
- Is deterministic and easy to test

## File references

- Algorithm: `backend/app/difficulty_adapter.py`
- Tracking model: `backend/app/models.py`
- Quiz flow endpoints: `backend/app/views.py`
