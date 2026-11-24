from scrapers.term_timer import newest_age_label

assert newest_age_label([]) == ""
assert newest_age_label(None) == ""
assert newest_age_label([{"age_days": None}, {}]) == ""
assert newest_age_label([{"age_days": 0}]) == "last new ad today"
assert newest_age_label([{"age_days": 1}, {"age_days": 5}]) == "last new ad yesterday"
assert newest_age_label([{"age_days": 9}, {"age_days": None}, {"age_days": 3}]) == "last new ad 3 days ago"
assert newest_age_label([{"age_days": 3.0}]) == "last new ad 3 days ago"
print("ok")
