"""Idempotent database seeding script for MarketUp AI local development & Buildathon test accounts.

Note: These pre-created accounts and credentials are for local development and
Buildathon demonstration ONLY — do NOT use them in a production environment.

Run with:
    python -m backend.seed

Safety guarantees:
- Uses email as unique identifier for users.
- Never drops collections or deletes existing data (ServeEase or MarketUp).
- Never overwrites existing user passwords or existing business profiles.
- Inserts only missing campaigns, content plans, and sample content items.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any

from backend.database import get_db
from backend.utils.security import hash_password


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _date_offset(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _build_seed_accounts() -> list[dict[str, Any]]:
    return [
        {
            "user": {
                "full_name": "Ananya Rao",
                "email": "bakery@marketup.test",
                "password": "Bakery@123",
            },
            "business": {
                "business_name": "Sweet Cravings Bakery",
                "category": "Bakery",
                "description": (
                    "Neighborhood artisan bakery in Bengaluru crafting custom birthday cakes, "
                    "Belgian chocolate desserts, and fresh weekend bakery treats."
                ),
                "products_services": (
                    "Custom birthday cakes, chocolate truffle cakes, weekend dessert boxes, "
                    "cupcakes, and festive bakery gift hampers"
                ),
                "target_audience": "Local families, birthday planners and young professionals.",
                "location": "Bengaluru, India",
                "platforms": ["Instagram", "Facebook"],
                "brand_voice": "Friendly and warm.",
            },
            "campaigns": [
                {
                    "campaign_name": "Birthday Cake Special",
                    "objective": "Promote customised birthday cakes.",
                    "product_or_service": "Customised Birthday Cakes",
                    "target_audience": "Local families and birthday planners in Bengaluru",
                    "description": (
                        "Highlight personalized theme cakes with 48-hour advance booking slots, "
                        "custom flavor pairings, and complimentary chocolate name toppers."
                    ),
                    "strategy": (
                        "Showcase custom birthday cake transformations via short reels and carousel posts, "
                        "paired with an easy WhatsApp/DM pre-order reminder for parents and event hosts."
                    ),
                    "platform": "Instagram",
                    "suggested_platforms": ["Instagram", "Facebook"],
                    "start_date": _date_offset(-2),
                    "end_date": _date_offset(12),
                    "duration": "14 days",
                    "budget": 4000.0,
                    "budget_breakdown": [
                        {
                            "item": "Local Instagram Reels Reach Boost",
                            "amount": 2200.0,
                            "percentage": 55.0,
                            "purpose": "Target local families and parents within 8 km",
                        },
                        {
                            "item": "Complimentary Toppers & Gift Cards",
                            "amount": 1000.0,
                            "percentage": 25.0,
                            "purpose": "Add delight value to early birthday pre-bookings",
                        },
                        {
                            "item": "In-Store Display & Menu Cards",
                            "amount": 800.0,
                            "percentage": 20.0,
                            "purpose": "Convert walk-in pastry buyers to custom cake orders",
                        },
                    ],
                    "promotional_ideas": [
                        "Before-and-after custom cake decorating reels",
                        "Complimentary personalized chocolate plaque on 1 kg+ birthday cakes",
                        "Parent testimonial highlights in Instagram Stories",
                    ],
                    "suggested_activities": [
                        "Post 3 custom cake showcase reels during evening family browsing hours",
                        "Pin a custom cake flavor & sizing guide to Instagram Highlights",
                    ],
                    "timeline": [
                        {
                            "phase": "Days 1-5",
                            "focus": "Awareness & Design Inspiration",
                            "activities": "Share top 5 birthday cake themes and flavor combinations.",
                        },
                        {
                            "phase": "Days 6-14",
                            "focus": "Pre-Order Conversion",
                            "activities": "Promote 48-hour custom booking slots and complimentary topper perk.",
                        },
                    ],
                    "promotional_messages": [
                        "Make every birthday unforgettable with a handcrafted custom cake from Sweet Cravings Bakery! Book 48 hours ahead and get a custom chocolate topper on us."
                    ],
                    "expected_outcomes": [
                        "Estimated 15-25 custom birthday cake inquiries during the two-week campaign (estimate only)."
                    ],
                    "status": "Active",
                },
                {
                    "campaign_name": "Weekend Sweet Treats",
                    "objective": "Increase weekend orders.",
                    "product_or_service": "Weekend Cake & Brownie Boxes",
                    "target_audience": "Young professionals and families in Bengaluru",
                    "description": (
                        "Drive Friday-to-Sunday bakery pre-orders with curated 4-piece pastry and "
                        "chocolate cake tasting boxes baked fresh every Saturday morning."
                    ),
                    "strategy": (
                        "Create Thursday evening pre-order urgency on Instagram and Facebook with "
                        "rich close-up dessert visuals and bundled family box pricing."
                    ),
                    "platform": "Instagram",
                    "suggested_platforms": ["Instagram", "Facebook"],
                    "start_date": _date_offset(0),
                    "end_date": _date_offset(7),
                    "duration": "7 days",
                    "budget": 3000.0,
                    "budget_breakdown": [
                        {
                            "item": "Weekend Box Meta Promotion",
                            "amount": 1800.0,
                            "percentage": 60.0,
                            "purpose": "Reach neighborhood dessert buyers Thursday-Saturday",
                        },
                        {
                            "item": "Sample Tasting Counter Portions",
                            "amount": 1200.0,
                            "percentage": 40.0,
                            "purpose": "Drive repeat weekend box pickups",
                        },
                    ],
                    "promotional_ideas": [
                        "Thursday 7 PM early-bird weekend box reservation reminder",
                        "Limited-batch weekend flavor reveal every Friday",
                    ],
                    "suggested_activities": [
                        "Publish warm chocolate glaze pour reel on Thursday evening",
                        "Share Saturday morning freshly boxed counter photos",
                    ],
                    "timeline": [
                        {
                            "phase": "Thu-Fri",
                            "focus": "Pre-Booking",
                            "activities": "Open weekend sweet treat box pre-orders.",
                        },
                        {
                            "phase": "Sat-Sun",
                            "focus": "Walk-In & Pickup",
                            "activities": "Post live counter availability stories.",
                        },
                    ],
                    "promotional_messages": [
                        "Weekend plans taste better with Sweet Cravings Bakery! Reserve your fresh Saturday Sweet Treats Box before Friday noon."
                    ],
                    "expected_outcomes": [
                        "Estimated 20-30 weekend dessert box bookings (estimate only)."
                    ],
                    "status": "Active",
                },
                {
                    "campaign_name": "Festive Bakery Offers",
                    "objective": "Promote seasonal bakery products.",
                    "product_or_service": "Festive Assorted Gift Hampers",
                    "target_audience": "Local families and corporate gifting buyers",
                    "description": (
                        "Promote handcrafted seasonal cookie tins, plum cakes, and festive dessert hampers "
                        "for family visits and neighborhood celebrations."
                    ),
                    "strategy": (
                        "Use warm festive packaging visuals and early-bird bulk hamper tiers across "
                        "Facebook and Instagram."
                    ),
                    "platform": "Facebook",
                    "suggested_platforms": ["Facebook", "Instagram"],
                    "start_date": _date_offset(5),
                    "end_date": _date_offset(20),
                    "duration": "15 days",
                    "budget": 5000.0,
                    "budget_breakdown": [
                        {
                            "item": "Facebook & Instagram Festive Boost",
                            "amount": 2500.0,
                            "percentage": 50.0,
                            "purpose": "Reach local families and festive shoppers",
                        },
                        {
                            "item": "Festive Packaging & Ribbons",
                            "amount": 1500.0,
                            "percentage": 30.0,
                            "purpose": "Premium gift-ready presentation",
                        },
                        {
                            "item": "Neighborhood Flyers & Tasting",
                            "amount": 1000.0,
                            "percentage": 20.0,
                            "purpose": "Promote bulk family gifting orders",
                        },
                    ],
                    "promotional_ideas": [
                        "Early-bird perk on orders of 5+ festive gift boxes",
                        "Customizable handwritten greeting tags in every hamper",
                    ],
                    "suggested_activities": [
                        "Share unboxing video of the festive hamper collection",
                        "Post festive flavor menu card on Facebook community groups",
                    ],
                    "timeline": [
                        {
                            "phase": "Week 1",
                            "focus": "Hamper Reveal",
                            "activities": "Announce seasonal lineup and early-bird gifting perks.",
                        },
                        {
                            "phase": "Week 2",
                            "focus": "Last-Chance Orders",
                            "activities": "Remind followers of pickup cutoff dates.",
                        },
                    ],
                    "promotional_messages": [
                        "Share warmth this season with Sweet Cravings Festive Bakery Hampers—baked fresh in small batches for your loved ones!"
                    ],
                    "expected_outcomes": [
                        "Estimated 35-50 seasonal hamper pre-orders (estimate only)."
                    ],
                    "status": "Draft",
                },
            ],
            "contents": [
                {
                    "title": "Custom Birthday Cake Promotion",
                    "platform": "Instagram",
                    "content_type": "Promotional Post",
                    "caption": (
                        "Celebrating someone special soon? At Sweet Cravings Bakery, every custom birthday cake "
                        "is baked from scratch with real butter, rich Belgian chocolate or fresh seasonal fruit, "
                        "and decorated to match your party theme."
                    ),
                    "hashtags": [
                        "#SweetCravingsBakery",
                        "#BengaluruCakes",
                        "#CustomBirthdayCake",
                        "#LocalBakery",
                    ],
                    "call_to_action": "DM us your party date and favorite flavor to reserve your custom cake slot!",
                    "is_sample": True,
                },
                {
                    "title": "Chocolate Cake Instagram Caption",
                    "platform": "Instagram",
                    "content_type": "Caption",
                    "caption": (
                        "Layers of moist dark cocoa sponge, silky 54% Belgian ganache, and zero shortcuts. "
                        "One slice of our signature chocolate truffle cake turns any ordinary evening into a celebration."
                    ),
                    "hashtags": [
                        "#ChocolateTruffleCake",
                        "#BengaluruFoodie",
                        "#FreshlyBaked",
                        "#SweetCravings",
                    ],
                    "call_to_action": "Tag a chocolate lover you'd share this slice with today!",
                    "is_sample": True,
                },
                {
                    "title": "Weekend Bakery Offer",
                    "platform": "Facebook",
                    "content_type": "Promotional Post",
                    "caption": (
                        "Weekend sweet tooth calling? Pre-book our Weekend Family Treat Box—featuring 1 half-kg "
                        "truffle cake and 4 assorted cupcakes—and enjoy freshly baked goodness ready for Saturday pickup."
                    ),
                    "hashtags": [
                        "#WeekendTreats",
                        "#BengaluruFamilies",
                        "#BakeryOffer",
                        "#SweetCravingsBakery",
                    ],
                    "call_to_action": "Visit our counter or call us by Friday 6 PM to reserve your weekend box.",
                    "is_sample": True,
                },
            ],
            "content_plans": [
                {
                    "title": "Custom Rainbow Birthday Cake Showcase",
                    "platform": "Instagram",
                    "content_type": "Promotional Post",
                    "description": "Post close-up carousel of our latest custom kids' birthday cake with flavor details.",
                    "hashtags": ["#CustomCakes", "#BengaluruBirthdays", "#SweetCravingsBakery"],
                    "scheduled_date": _date_offset(-1),
                    "status": "Completed",
                },
                {
                    "title": "Behind the Scenes: Whipping Belgian Ganache",
                    "platform": "Instagram",
                    "content_type": "Reel Script",
                    "description": "15-second reel showing morning chocolate glaze pour and cake frosting prep.",
                    "hashtags": ["#BakeryLife", "#ChocolateGanache", "#FreshlyBaked"],
                    "scheduled_date": _date_offset(0),
                    "status": "Planned",
                },
                {
                    "title": "Customer Birthday Review Spotlight",
                    "platform": "Facebook",
                    "content_type": "Caption",
                    "description": "Share a warm family celebration photo and review from last weekend's custom cake order.",
                    "hashtags": ["#HappyCustomers", "#BengaluruBakery", "#CelebrationCakes"],
                    "scheduled_date": _date_offset(1),
                    "status": "Planned",
                },
                {
                    "title": "Weekend Sweet Treats Pre-Order Reminder",
                    "platform": "Instagram",
                    "content_type": "Promotional Post",
                    "description": "Announce limited Saturday pastry & cake boxes with Friday pre-booking cutoff.",
                    "hashtags": ["#WeekendSweetTreats", "#DessertBox", "#IndiranagarEats"],
                    "scheduled_date": _date_offset(3),
                    "status": "Planned",
                },
                {
                    "title": "Festive Hamper Preview Teaser",
                    "platform": "Facebook",
                    "content_type": "Product Description",
                    "description": "Draft preview post introducing seasonal cookie and brownie gift boxes.",
                    "hashtags": ["#FestiveBakery", "#GiftHampers", "#SweetCravings"],
                    "scheduled_date": _date_offset(5),
                    "status": "Draft",
                },
            ],
        },
        {
            "user": {
                "full_name": "Rahul Sharma",
                "email": "cafe@marketup.test",
                "password": "Cafe@123",
            },
            "business": {
                "business_name": "Brew & Bean Café",
                "category": "Café",
                "description": (
                    "Modern neighborhood coffee house in Hyderabad serving single-origin pour-overs, "
                    "signature cold coffees, and comfortable work-friendly seating."
                ),
                "products_services": (
                    "Specialty espresso drinks, cold coffee blends, student combo meals, "
                    "artisanal sandwiches, and high-speed Wi-Fi workspace passes"
                ),
                "target_audience": "College students, remote workers and coffee lovers.",
                "location": "Hyderabad, India",
                "platforms": ["Instagram", "LinkedIn"],
                "brand_voice": "Modern, casual and welcoming.",
            },
            "campaigns": [
                {
                    "campaign_name": "Student Coffee Offers",
                    "objective": "Attract college students.",
                    "product_or_service": "Student Iced Coffee & Snack Combo",
                    "target_audience": "College students and campus groups in Hyderabad",
                    "description": (
                        "Offer a pocket-friendly student combo with valid college ID on weekday afternoons, "
                        "turning quiet 2-5 PM hours into lively study hangouts."
                    ),
                    "strategy": (
                        "Run playful Instagram Stories and campus-area geo-promotions highlighting affordable "
                        "coffee + snack combos and group study tables."
                    ),
                    "platform": "Instagram",
                    "suggested_platforms": ["Instagram", "Facebook"],
                    "start_date": _date_offset(-3),
                    "end_date": _date_offset(11),
                    "duration": "14 days",
                    "budget": 3500.0,
                    "budget_breakdown": [
                        {
                            "item": "Campus Geo-Targeted Instagram Ads",
                            "amount": 2000.0,
                            "percentage": 57.1,
                            "purpose": "Reach students within 4 km of nearby colleges",
                        },
                        {
                            "item": "Student Combo Discount Subsidy",
                            "amount": 1000.0,
                            "percentage": 28.6,
                            "purpose": "Support ₹149 iced coffee + muffin afternoon deal",
                        },
                        {
                            "item": "Table Tent QR Cards",
                            "amount": 500.0,
                            "percentage": 14.3,
                            "purpose": "Encourage friend referrals and Instagram tags",
                        },
                    ],
                    "promotional_ideas": [
                        "Show student ID between 2-5 PM for 20% off signature iced coffees",
                        "Bring 3 friends study-group free cookie perk",
                    ],
                    "suggested_activities": [
                        "Post 2 relatable student exam-prep reels",
                        "Share user-generated café study desk photos in Stories",
                    ],
                    "timeline": [
                        {
                            "phase": "Week 1",
                            "focus": "Campus Awareness",
                            "activities": "Launch afternoon student ID offer reel and local boost.",
                        },
                        {
                            "phase": "Week 2",
                            "focus": "Group Hangouts",
                            "activities": "Promote study-squad combo and Instagram tag contest.",
                        },
                    ],
                    "promotional_messages": [
                        "Need a study fuel upgrade? Flash your college ID at Brew & Bean Café from 2-5 PM for special student coffee combos!"
                    ],
                    "expected_outcomes": [
                        "Estimated 30-45 additional student visits per week during afternoon hours (estimate only)."
                    ],
                    "status": "Active",
                },
                {
                    "campaign_name": "Work From Café",
                    "objective": "Promote the café as a productive workspace.",
                    "product_or_service": "Work From Café Day Pass",
                    "target_audience": "Remote workers, freelancers and startup builders in Hyderabad",
                    "description": (
                        "Position Brew & Bean Café as a calm weekday remote-work hub featuring power outlets, "
                        "fast Wi-Fi, and bottomless filter coffee + lunch credit."
                    ),
                    "strategy": (
                        "Target Hyderabad tech professionals and freelancers on LinkedIn and Instagram with "
                        "clean desk-setup photography and productivity pass benefits."
                    ),
                    "platform": "LinkedIn",
                    "suggested_platforms": ["LinkedIn", "Instagram"],
                    "start_date": _date_offset(-1),
                    "end_date": _date_offset(13),
                    "duration": "14 days",
                    "budget": 4500.0,
                    "budget_breakdown": [
                        {
                            "item": "LinkedIn & Instagram Local Promotion",
                            "amount": 2500.0,
                            "percentage": 55.6,
                            "purpose": "Reach freelancers and remote professionals in Hyderabad",
                        },
                        {
                            "item": "Workspace Pass Welcome Perk",
                            "amount": 1200.0,
                            "percentage": 26.7,
                            "purpose": "Include complimentary espresso refill on day passes",
                        },
                        {
                            "item": "Desk Wi-Fi & Pass Cards",
                            "amount": 800.0,
                            "percentage": 17.7,
                            "purpose": "Seamless onboarding at café tables",
                        },
                    ],
                    "promotional_ideas": [
                        "Work From Café Pass: Wi-Fi + 2 specialty coffees + toasted panini",
                        "Founder & Freelancer Friday coffee meetup hour",
                    ],
                    "suggested_activities": [
                        "Publish LinkedIn post showcasing quiet seating & power sockets",
                        "Share short tour reel of the morning workspace vibe",
                    ],
                    "timeline": [
                        {
                            "phase": "Days 1-7",
                            "focus": "Workspace Launch",
                            "activities": "Introduce Work From Café pass on LinkedIn and Instagram.",
                        },
                        {
                            "phase": "Days 8-14",
                            "focus": "Weekday Habit Building",
                            "activities": "Highlight Tuesday-Thursday remote worker perks.",
                        },
                    ],
                    "promotional_messages": [
                        "Trade kitchen-table distractions for fast Wi-Fi, power outlets, and fresh pour-overs. Try Brew & Bean's Work From Café Day Pass!"
                    ],
                    "expected_outcomes": [
                        "Estimated 20-35 weekday workspace pass bookings (estimate only)."
                    ],
                    "status": "Active",
                },
                {
                    "campaign_name": "Cold Coffee Summer Campaign",
                    "objective": "Increase cold beverage sales.",
                    "product_or_service": "Hazelnut Cold Brew & Iced Mocha",
                    "target_audience": "Coffee lovers and evening commuters in Hyderabad",
                    "description": (
                        "Spotlight chilled espresso tonics, creamy hazelnut cold coffee, and 18-hour cold brew "
                        "to boost afternoon and evening beverage orders."
                    ),
                    "strategy": (
                        "Use crisp ice-pour reels and refresh-hour pricing to capture Hyderabad's warm-weather coffee cravings."
                    ),
                    "platform": "Instagram",
                    "suggested_platforms": ["Instagram", "Facebook"],
                    "start_date": _date_offset(-15),
                    "end_date": _date_offset(-1),
                    "duration": "14 days",
                    "budget": 3000.0,
                    "budget_breakdown": [
                        {
                            "item": "Instagram Reels Promotion",
                            "amount": 1800.0,
                            "percentage": 60.0,
                            "purpose": "Showcase iced coffee pours to local coffee lovers",
                        },
                        {
                            "item": "Seasonal Syrup & Garnish Trial",
                            "amount": 1200.0,
                            "percentage": 40.0,
                            "purpose": "Feature hazelnut & caramel cold coffee specials",
                        },
                    ],
                    "promotional_ideas": [
                        "Slow-motion espresso-over-ice pour reel",
                        "Buy 1 Get 1 50% off during 4-6 PM Cool Down Hour",
                    ],
                    "suggested_activities": [
                        "Post refreshing cold brew recipe reel",
                        "Collect customer polls on favorite iced flavor",
                    ],
                    "timeline": [
                        {
                            "phase": "Week 1",
                            "focus": "Menu Launch",
                            "activities": "Unveil 3 signature summer cold coffees.",
                        },
                        {
                            "phase": "Week 2",
                            "focus": "Happy Hour Push",
                            "activities": "Promote 4-6 PM cold beverage duo deal.",
                        },
                    ],
                    "promotional_messages": [
                        "Beat the Hyderabad heat with our silky Hazelnut Cold Coffee & 18-hour Cold Brew—poured fresh all day at Brew & Bean Café!"
                    ],
                    "expected_outcomes": [
                        "Estimated 25-40% increase in afternoon cold beverage orders during campaign window (estimate only)."
                    ],
                    "status": "Completed",
                },
            ],
            "contents": [
                {
                    "title": "New Coffee Launch",
                    "platform": "Instagram",
                    "content_type": "Promotional Post",
                    "caption": (
                        "Meet our newest roast on the bar: Chikmagalur Single-Origin Honey Pour-Over! "
                        "Notes of roasted almond, jaggery caramel, and bright citrus—brewed fresh to order "
                        "for Hyderabad's true coffee lovers."
                    ),
                    "hashtags": [
                        "#BrewAndBeanCafe",
                        "#HyderabadCoffee",
                        "#SingleOrigin",
                        "#CoffeeLaunch",
                    ],
                    "call_to_action": "Drop by our Jubilee Hills bar this week and ask for the new Honey Pour-Over!",
                    "is_sample": True,
                },
                {
                    "title": "Student Discount Promotion",
                    "platform": "Instagram",
                    "content_type": "Caption",
                    "caption": (
                        "Assignments piling up? Bring your laptop, flash your college ID between 2 PM and 5 PM, "
                        "and enjoy 20% off our signature iced lattes and cold brews—plus free high-speed Wi-Fi."
                    ),
                    "hashtags": [
                        "#StudentLifeHyderabad",
                        "#CafeStudyVibes",
                        "#BrewAndBean",
                        "#CoffeeDiscount",
                    ],
                    "call_to_action": "Tag your study partner and claim your student deal today!",
                    "is_sample": True,
                },
                {
                    "title": "Café Workspace Promotion",
                    "platform": "LinkedIn",
                    "content_type": "Promotional Post",
                    "caption": (
                        "Looking for a calm, reliable workspace outside the home office? Brew & Bean Café offers "
                        "ergonomic seating, power outlets at every table, 200 Mbps Wi-Fi, and our all-day "
                        "Work From Café pass with freshly brewed specialty coffee."
                    ),
                    "hashtags": [
                        "#WorkFromCafe",
                        "#RemoteWorkHyderabad",
                        "#StartupLife",
                        "#BrewAndBeanCafe",
                    ],
                    "call_to_action": "Book your desk or drop in tomorrow morning—your corner seat is waiting.",
                    "is_sample": True,
                },
            ],
            "content_plans": [
                {
                    "title": "Single-Origin Pour-Over Bar Intro",
                    "platform": "Instagram",
                    "content_type": "Promotional Post",
                    "description": "Introduce our new Chikmagalur pour-over tasting notes with bright bar photo.",
                    "hashtags": ["#HyderabadCoffee", "#PourOver", "#BrewAndBeanCafe"],
                    "scheduled_date": _date_offset(-2),
                    "status": "Completed",
                },
                {
                    "title": "Work From Café Desk Tour",
                    "platform": "LinkedIn",
                    "content_type": "Reel Script",
                    "description": "Short tour showing quiet window seats, plug points, and fast Wi-Fi setup.",
                    "hashtags": ["#WorkFromCafe", "#RemoteWork", "#HyderabadStartups"],
                    "scheduled_date": _date_offset(0),
                    "status": "Planned",
                },
                {
                    "title": "2-5 PM Student Happy Hour Reminder",
                    "platform": "Instagram",
                    "content_type": "Caption",
                    "description": "Promote 20% student ID discount on iced lattes and snack combos.",
                    "hashtags": ["#StudentOffer", "#IcedCoffee", "#BrewAndBean"],
                    "scheduled_date": _date_offset(2),
                    "status": "Planned",
                },
                {
                    "title": "Iced Hazelnut Espresso Pour Reel",
                    "platform": "Instagram",
                    "content_type": "Reel Script",
                    "description": "Satisfying slow-motion ice and espresso swirl clip for afternoon cravings.",
                    "hashtags": ["#ColdCoffee", "#CoffeeReels", "#HyderabadEats"],
                    "scheduled_date": _date_offset(4),
                    "status": "Planned",
                },
                {
                    "title": "Weekend Acoustic Coffee Evening",
                    "platform": "Instagram",
                    "content_type": "Promotional Post",
                    "description": "Draft announcement for Saturday evening acoustic jam + specialty brews.",
                    "hashtags": ["#WeekendVibes", "#CafeEvents", "#BrewAndBeanCafe"],
                    "scheduled_date": _date_offset(6),
                    "status": "Draft",
                },
            ],
        },
        {
            "user": {
                "full_name": "Priya Reddy",
                "email": "restaurant@marketup.test",
                "password": "Restaurant@123",
            },
            "business": {
                "business_name": "Spice Garden Restaurant",
                "category": "Restaurant",
                "description": (
                    "Welcoming family restaurant in Warangal known for authentic regional Telangana dishes, "
                    "royal weekend thalis, and satisfying weekday executive lunch combos."
                ),
                "products_services": (
                    "Regional Telangana specialties, special festive thalis, family weekend dinner platters, "
                    "weekday lunch combos, and group dining reservations"
                ),
                "target_audience": "Families, food lovers and working professionals.",
                "location": "Warangal, India",
                "platforms": ["Instagram", "Facebook"],
                "brand_voice": "Professional, inviting and energetic.",
            },
            "campaigns": [
                {
                    "campaign_name": "Family Dining Weekend",
                    "objective": "Increase family reservations.",
                    "product_or_service": "Weekend Family Feast Platter",
                    "target_audience": "Families and weekend diners in Warangal",
                    "description": (
                        "Encourage Friday-Sunday family table bookings with curated multi-course sharing "
                        "platters, kid-friendly starters, and priority seating for reserved tables."
                    ),
                    "strategy": (
                        "Feature warm family dining table scenes and feast platter highlights on Facebook "
                        "and Instagram with direct phone/link table booking CTAs."
                    ),
                    "platform": "Facebook",
                    "suggested_platforms": ["Facebook", "Instagram"],
                    "start_date": _date_offset(-1),
                    "end_date": _date_offset(13),
                    "duration": "14 days",
                    "budget": 6000.0,
                    "budget_breakdown": [
                        {
                            "item": "Warangal Family Audience Meta Ads",
                            "amount": 3300.0,
                            "percentage": 55.0,
                            "purpose": "Reach local families planning Friday-Sunday outings",
                        },
                        {
                            "item": "Complimentary Dessert Bowl for Reservations",
                            "amount": 1700.0,
                            "percentage": 28.3,
                            "purpose": "Incentivize advance table bookings of 4+ guests",
                        },
                        {
                            "item": "Photography & Menu Table Inserts",
                            "amount": 1000.0,
                            "percentage": 16.7,
                            "purpose": "Showcase weekend family sharing combos",
                        },
                    ],
                    "promotional_ideas": [
                        "Complimentary double ka meetha for tables of 4+ booked before 5 PM",
                        "Weekend Grand Family Platter value bundle",
                    ],
                    "suggested_activities": [
                        "Post vibrant family feast table reel on Thursday evening",
                        "Share chef-plated biryani & curry close-ups on Facebook",
                    ],
                    "timeline": [
                        {
                            "phase": "Week 1",
                            "focus": "Reservation Awareness",
                            "activities": "Launch Family Dining Weekend reel and local ad.",
                        },
                        {
                            "phase": "Week 2",
                            "focus": "Repeat Family Visits",
                            "activities": "Share smiling diner feedback and dessert perk reminder.",
                        },
                    ],
                    "promotional_messages": [
                        "Gather the whole family around flavor this weekend at Spice Garden Restaurant! Reserve your table of 4+ and enjoy a complimentary dessert platter."
                    ],
                    "expected_outcomes": [
                        "Estimated 25-40 additional weekend family table reservations (estimate only)."
                    ],
                    "status": "Active",
                },
                {
                    "campaign_name": "Regional Food Festival",
                    "objective": "Promote special regional dishes.",
                    "product_or_service": "Telangana Heritage Thali & Regional Specials",
                    "target_audience": "Food lovers and culture-seeking diners in Warangal",
                    "description": (
                        "Celebrate authentic Telangana culinary heritage with limited-edition regional curries, "
                        "millet rotis, and slow-cooked biryanis prepared with heirloom spices."
                    ),
                    "strategy": (
                        "Tell the story behind each regional dish with chef reels, ingredient spotlights, "
                        "and foodie influencer invitations."
                    ),
                    "platform": "Instagram",
                    "suggested_platforms": ["Instagram", "Facebook"],
                    "start_date": _date_offset(0),
                    "end_date": _date_offset(10),
                    "duration": "10 days",
                    "budget": 7500.0,
                    "budget_breakdown": [
                        {
                            "item": "Instagram & Facebook Festival Promotion",
                            "amount": 4000.0,
                            "percentage": 53.3,
                            "purpose": "Drive awareness among Warangal food enthusiasts",
                        },
                        {
                            "item": "Local Food Creator Tasting Invites",
                            "amount": 2000.0,
                            "percentage": 26.7,
                            "purpose": "Authentic dish reviews and dining reels",
                        },
                        {
                            "item": "Festival Banner & Special Menu Print",
                            "amount": 1500.0,
                            "percentage": 20.0,
                            "purpose": "Highlight limited-time regional menu in-house",
                        },
                    ],
                    "promotional_ideas": [
                        "Chef's daily regional dish story series",
                        "Festival Thali tasting challenge for local food bloggers",
                    ],
                    "suggested_activities": [
                        "Publish sizzling regional platter reel on opening day",
                        "Post full Regional Food Festival menu card on Facebook & Instagram",
                    ],
                    "timeline": [
                        {
                            "phase": "Days 1-4",
                            "focus": "Festival Grand Opening",
                            "activities": "Unveil festival menu and host local food creators.",
                        },
                        {
                            "phase": "Days 5-10",
                            "focus": "Signature Dish Spotlights",
                            "activities": "Feature top 3 regional favorites and final weekend call.",
                        },
                    ],
                    "promotional_messages": [
                        "Taste the authentic heritage of Telangana at Spice Garden's Regional Food Festival—10 days of heirloom recipes cooked fresh daily!"
                    ],
                    "expected_outcomes": [
                        "Estimated 180-250 special festival thalis served across 10 days (estimate only)."
                    ],
                    "status": "Active",
                },
                {
                    "campaign_name": "Lunch Combo Offers",
                    "objective": "Increase weekday lunch customers.",
                    "product_or_service": "Executive Express Lunch Combo",
                    "target_audience": "Working professionals and office teams in Warangal",
                    "description": (
                        "Introduce a fast 15-minute served weekday lunch combo (12:30-3:00 PM) tailored for "
                        "office teams and working professionals seeking homestyle flavor on a schedule."
                    ),
                    "strategy": (
                        "Highlight quick weekday service, balanced combo pricing, and office group pre-ordering "
                        "across Instagram and local Facebook feeds."
                    ),
                    "platform": "Instagram",
                    "suggested_platforms": ["Instagram", "Facebook"],
                    "start_date": _date_offset(4),
                    "end_date": _date_offset(18),
                    "duration": "14 days",
                    "budget": 3500.0,
                    "budget_breakdown": [
                        {
                            "item": "Weekday Geo-Targeted Lunch Promotion",
                            "amount": 2100.0,
                            "percentage": 60.0,
                            "purpose": "Reach office hubs during 11 AM - 1 PM lunch planning",
                        },
                        {
                            "item": "Corporate Team Pre-Order Flyers",
                            "amount": 1400.0,
                            "percentage": 40.0,
                            "purpose": "Distribute combo menu cards to nearby offices",
                        },
                    ],
                    "promotional_ideas": [
                        "Express 15-minute table service guarantee on weekday combos",
                        "Free buttermilk or sweet pan with group bookings of 5+ colleagues",
                    ],
                    "suggested_activities": [
                        "Schedule morning 11:30 AM lunch combo reminder stories",
                        "Post overhead platter comparison of Veg & Non-Veg lunch combos",
                    ],
                    "timeline": [
                        {
                            "phase": "Week 1",
                            "focus": "Office Awareness",
                            "activities": "Announce weekday express lunch combo hours and pricing.",
                        },
                        {
                            "phase": "Week 2",
                            "focus": "Team Lunch Bookings",
                            "activities": "Promote group colleague lunch pre-orders.",
                        },
                    ],
                    "promotional_messages": [
                        "Short lunch break? Enjoy Spice Garden's Express Weekday Lunch Combo—served hot in 15 minutes from 12:30 to 3:00 PM!"
                    ],
                    "expected_outcomes": [
                        "Estimated 20-30 weekday lunch combo covers per day (estimate only)."
                    ],
                    "status": "Draft",
                },
            ],
            "contents": [
                {
                    "title": "Family Dining Promotion",
                    "platform": "Facebook",
                    "content_type": "Promotional Post",
                    "caption": (
                        "Nothing brings a family together like a table full of warm, aromatic dishes made with love. "
                        "Join us at Spice Garden Restaurant this weekend for our Grand Family Feast—spacious seating, "
                        "crowd-pleasing starters, and authentic flavors for every generation."
                    ),
                    "hashtags": [
                        "#SpiceGardenWarangal",
                        "#FamilyDining",
                        "#WarangalFoodies",
                        "#WeekendFeast",
                    ],
                    "call_to_action": "Call us today to reserve your family table and skip the weekend wait!",
                    "is_sample": True,
                },
                {
                    "title": "Special Thali Promotion",
                    "platform": "Instagram",
                    "content_type": "Product Description",
                    "caption": (
                        "Experience 12 authentic flavors on one royal plate! Our Telangana Special Heritage Thali "
                        "brings together slow-simmered regional curries, crisp papad, aromatic ghee rice, "
                        "traditional chutneys, and warm homestyle dessert."
                    ),
                    "hashtags": [
                        "#TelanganaThali",
                        "#RegionalFoodFestival",
                        "#SpiceGardenRestaurant",
                        "#WarangalEats",
                    ],
                    "call_to_action": "Visit Spice Garden Restaurant today—served fresh for lunch and dinner!",
                    "is_sample": True,
                },
                {
                    "title": "Weekend Restaurant Offer",
                    "platform": "Instagram",
                    "content_type": "Caption",
                    "caption": (
                        "Weekend cravings sorted! Book a table of 4 or more at Spice Garden Restaurant this "
                        "Friday to Sunday and enjoy a complimentary chef-special dessert platter on the house."
                    ),
                    "hashtags": [
                        "#WeekendOffer",
                        "#WarangalDining",
                        "#SpiceGarden",
                        "#FoodLovers",
                    ],
                    "call_to_action": "Tap the call button or DM us your preferred dinner slot now!",
                    "is_sample": True,
                },
            ],
            "content_plans": [
                {
                    "title": "Telangana Special Thali Platter Reveal",
                    "platform": "Instagram",
                    "content_type": "Product Description",
                    "description": "High-angle photo of all 12 dishes in our Regional Heritage Thali.",
                    "hashtags": ["#TelanganaThali", "#SpiceGardenWarangal", "#RegionalFood"],
                    "scheduled_date": _date_offset(-2),
                    "status": "Completed",
                },
                {
                    "title": "Chef's Spice Roasting Behind-the-Scenes",
                    "platform": "Instagram",
                    "content_type": "Reel Script",
                    "description": "20-second kitchen reel highlighting fresh whole spices and slow-cooked curry.",
                    "hashtags": ["#BehindTheScenes", "#IndianKitchen", "#SpiceGarden"],
                    "scheduled_date": _date_offset(0),
                    "status": "Planned",
                },
                {
                    "title": "Family Dining Weekend Table Booking Post",
                    "platform": "Facebook",
                    "content_type": "Promotional Post",
                    "description": "Invite local families to reserve Friday-Sunday dinner tables with dessert perk.",
                    "hashtags": ["#FamilyDining", "#WarangalRestaurants", "#WeekendPlans"],
                    "scheduled_date": _date_offset(2),
                    "status": "Planned",
                },
                {
                    "title": "Weekday Express Lunch Combo Guide",
                    "platform": "Instagram",
                    "content_type": "Caption",
                    "description": "Share Veg & Non-Veg lunch combo options for busy working professionals.",
                    "hashtags": ["#LunchCombo", "#WarangalOffices", "#SpiceGarden"],
                    "scheduled_date": _date_offset(4),
                    "status": "Planned",
                },
                {
                    "title": "Regional Food Festival Finale Reminder",
                    "platform": "Facebook",
                    "content_type": "Promotional Post",
                    "description": "Draft reminder for final weekend of the Regional Food Festival menu.",
                    "hashtags": ["#FoodFestival", "#TelanganaCuisine", "#SpiceGardenWarangal"],
                    "scheduled_date": _date_offset(6),
                    "status": "Draft",
                },
            ],
        },
    ]


def seed_database() -> dict[str, Any]:
    """Idempotently seed the 3 MarketUp AI test accounts and their data."""
    db = get_db()
    now = _utc_now()
    summary: dict[str, Any] = {"accounts": []}

    for account in _build_seed_accounts():
        user_info = account["user"]
        email = user_info["email"].lower().strip()

        # 1. User (unique by email; never overwrite existing password/user)
        existing_user = db["users"].find_one({"email": email})
        if existing_user:
            user_id = existing_user["_id"]
            user_created = False
        else:
            res = db["users"].insert_one(
                {
                    "full_name": user_info["full_name"],
                    "email": email,
                    "password_hash": hash_password(user_info["password"]),
                    "created_at": now,
                }
            )
            user_id = res.inserted_id
            user_created = True

        # 2. Business Profile (unique by user_id; never overwrite existing profile)
        existing_biz = db["businesses"].find_one({"user_id": user_id})
        if existing_biz:
            business_id = existing_biz["_id"]
            biz_created = False
        else:
            biz_doc = {
                "user_id": user_id,
                **account["business"],
                "created_at": now,
                "updated_at": now,
            }
            res = db["businesses"].insert_one(biz_doc)
            business_id = res.inserted_id
            biz_created = True

        # 3. Campaigns (unique per user by campaign_name)
        campaigns_inserted = 0
        for camp in account["campaigns"]:
            if not db["campaigns"].find_one(
                {"user_id": user_id, "campaign_name": camp["campaign_name"]}
            ):
                db["campaigns"].insert_one(
                    {
                        "user_id": user_id,
                        "business_id": business_id,
                        **camp,
                        "created_at": now,
                    }
                )
                campaigns_inserted += 1

        # 4. Saved Sample Content (unique per user by title)
        contents_inserted = 0
        for item in account["contents"]:
            if not db["contents"].find_one(
                {"user_id": user_id, "title": item["title"]}
            ):
                db["contents"].insert_one(
                    {
                        "user_id": user_id,
                        "business_id": business_id,
                        **item,
                        "created_at": now,
                    }
                )
                contents_inserted += 1

        # 5. Content Planner Schedule (unique per user by title)
        plans_inserted = 0
        for plan in account["content_plans"]:
            if not db["content_plans"].find_one(
                {"user_id": user_id, "title": plan["title"]}
            ):
                db["content_plans"].insert_one(
                    {
                        "user_id": user_id,
                        "business_id": business_id,
                        "content_id": None,
                        **plan,
                        "created_at": now,
                    }
                )
                plans_inserted += 1

        summary["accounts"].append(
            {
                "email": email,
                "business_name": account["business"]["business_name"],
                "user_created": user_created,
                "business_created": biz_created,
                "campaigns_inserted": campaigns_inserted,
                "contents_inserted": contents_inserted,
                "plans_inserted": plans_inserted,
            }
        )

    return summary


if __name__ == "__main__":
    result = seed_database()
    print("MarketUp AI database seeding completed:")
    for acc in result["accounts"]:
        print(
            f" - {acc['business_name']} ({acc['email']}): "
            f"user_created={acc['user_created']}, business_created={acc['business_created']}, "
            f"campaigns+={acc['campaigns_inserted']}, contents+={acc['contents_inserted']}, "
            f"plans+={acc['plans_inserted']}"
        )
