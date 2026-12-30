"""Milestone moments: what the overlay plays at 25%, 50% and 75% of the daily target."""

MILESTONES = (0.25, 0.50, 0.75)

# clock key: (effect = FxMixin._cel_<effect>, one line per milestone).  Other clocks use their category's moment.
CLOCK_MOMENTS = {
    "saiyan":      ("power",     ("Super Saiyan 2!", "Super Saiyan God!", "Ultra Instinct!")),
    "kamehameha":  ("power",     ("KA... ME...", "HA... ME...", "Super Saiyan Blue!")),
    "duel":        ("power",     ("Chakra rising!", "Jutsu charging!", "Almost in range!")),
    "fusion":      ("power",     ("Fu...", "...sion...", "Nearly fused!")),
    "aura":        ("power",     ("Power up!", "Limit break!", "Full power soon!")),
    "dragonballs": ("fireworks", ("Radar ping!", "Halfway to the wish!", "Shenron stirs!")),
    "voyage":      ("fireworks", ("Wind in the sails!", "Half the sea crossed!", "Land soon!")),
    "quest":       ("burst",     ("Rank up!", "Halfway! Rank up!", "Final stage!")),
    "mario":       ("coins",     ("Coin streak!", "Halfway there!", "Flag ahead!")),
    "sonic":       ("coins",     ("Ring streak!", "Halfway! Speed up!", "Goal sign ahead!")),
    "justdoit":    ("burst",     ("Good start!", "Don't stop now!", "Finish it!")),
    "ramen":       ("sakura",    ("Water's boiling!", "Noodles in!", "Almost served!")),
}
CATEGORY_MOMENTS = {
    "sport":   ("confetti",  ("First quarter!", "Half time!", "Last quarter!")),
    "adv":     ("burst",     ("Quest begun!", "Halfway point!", "Final stretch!")),
    "game":    ("coins",     ("Checkpoint!", "Halfway there!", "Last level!")),
    "magic":   ("fireworks", ("Spell cast!", "Half the magic!", "Nearly complete!")),
    "cute":    ("sakura",    ("Nice start!", "Halfway! Yay!", "So close now!")),
    "tech":    ("burst",     ("Systems warm!", "Half charged!", "Final phase!")),
    "classic": ("confetti",  ("Good start!", "Halfway there!", "Final stretch!")),
}

# the banner behind each effect: a colour its particles stand out on
BANNERS = {"power": "#6fa8ff", "coins": "#5cc8ff", "sakura": "#a8e6b0", "burst": "#b79cff", "fireworks": "#b79cff",
           "confetti": "#5fd8c8"}


def milestone_stage(progress):
    """How many milestones a progress of 0..1 has passed."""
    return sum(progress >= m for m in MILESTONES)
