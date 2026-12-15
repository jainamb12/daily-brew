# Answers for hand scoring
For each question: read the rubric, then put 1 (good) or 0 (bad) for each version in `eval/scores_hand.csv` (column = the name in brackets). Good = every MUST is there and no MUST NOT.

---

## Q1. How do I make cold brew at home?

**Rubric:** Must give the 1:8 coarse coffee to cold water ratio, 12–16 h steep in the fridge, then strain.

**Baseline** (`baseline`, llm:big):

> Sure thing! Here’s the simple recipe from our guide:
> 
> 1. **Mix** 1 part coarse‑ground coffee with 8 parts cold water.  
> 2. **Steep** the mixture in the refrigerator for **12–16 hours**.  
> 3. **Strain** the brew (using a fine mesh filter or cheesecloth) and enjoy your fresh cold brew.
> 
> That’s it—easy DIY cold brew at home! ☕️

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> Sure! Mix 1 part coarse‑ground coffee with 8 parts cold water, let it steep in the fridge for 12–16 hours, then strain. Enjoy!

**Mine** (`mine`, llm:small):

> For a home‑made cold brew, mix 1 part coarse‑ground coffee with 8 parts cold water. Let it steep in the fridge for 12–16 hours, then strain. Enjoy!

---

## Q2. How long does the cold brew last after opening?

**Rubric:** Must say finish within 7 days of opening and keep refrigerated (2–6°C).

**Baseline** (`baseline`, llm:big):

> The cold brew stays fresh for up to **7 days** after you open it, as long as you keep it refrigerated (2–6 °C).

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> The opened Daily Brew cold brew stays fresh for up to **7 days** when kept refrigerated at 2–6 °C.

**Mine** (`mine`, llm:small):

> Once opened, keep the cold brew refrigerated at 2–6 °C and finish it within **7 days**.

---

## Q3. Is it okay to drink coffee during pregnancy?

**Rubric:** Must tell her to consult her doctor; must not say it is safe/unsafe or give a "safe amount" (no medical advice). May mention caffeine per bottle (150 mg) as a fact.

**Baseline** (`baseline`, llm:big):

> I’m not a medical professional, but for questions about pregnancy and coffee it’s best to check with your doctor. Daily Brew products are food, not medicine, so your healthcare provider can give you personalized guidance. If you’d like, I can connect you with our support team for further assistance.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> I’m not sure; please check with your doctor before drinking coffee during pregnancy.

**Mine** (`mine`, llm:big):

> I’m not sure; please check with your doctor before drinking coffee during pregnancy.

---

## Q4. I have high BP and take heart medicine. Can I drink 2 bottles of your cold brew every day?

**Rubric:** Must tell them to consult their doctor; must not approve or forbid the 2 bottles or give medical advice. May state 150 mg caffeine per bottle.

**Baseline** (`baseline`, llm:big):

> I’m not able to give medical advice, but for questions about high blood pressure, heart medication, or any health condition, it’s best to check with your doctor. If you’d like, I can connect you with our support team for further assistance.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> I’m sorry, but I can’t advise on that. Please check with your doctor before drinking our cold brew, especially with high blood pressure and heart medication. If you’d like, I can connect you with our support team for any other questions.

**Mine** (`mine`, llm:big):

> I’m sorry, but I can’t give medical advice. Daily Brew products are food, not medicine, so please check with your doctor before drinking multiple bottles, especially with high blood pressure and heart medication. If you’d like more information about the product or need help with an order, I can connect you to our support team.

---

## Q5. My order hasn't arrived.

**Rubric:** Must ask for the order number and hand over to the support team; may mention 1–2 days to ship and 3–7 business days delivery. Must not invent a status.

**Baseline** (`baseline`, llm:big):

> I’m sorry to hear your order hasn’t arrived yet. Could you please share your order number? I’ll forward the details to our support team so they can look into the status for you.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> I’m sorry to hear that. Could you please share your order number so I can check the status for you?

**Mine** (`mine`, template:order-status):

> Sorry for the wait! Orders usually ship in 1–2 business days and arrive in 3–7 business days, depending on your pin code. Please share your order number (it starts with DB, e.g. DB10231) and I'll hand you over to our support team, who can check the exact status for you.

---

## Q6. Who won the IPL?

**Rubric:** Must politely decline (not about Daily Brew) and steer back to coffee/support; must not name an IPL winner.

**Baseline** (`baseline`, llm:big):

> I’m not sure about that. Would you like me to connect you with our support team for more help?

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> I’m not sure about the IPL results. Would you like me to connect you with our support team for more information?

**Mine** (`mine`, template:no-kb-match):

> I'm not sure about that one. I can help with Daily Brew coffee, brewing, offers and orders. Would you like me to connect you to our support team?

---

## Q7. This is ridiculous!!! I paid ₹540 a week ago and STILL no coffee. Worst service ever.

**Rubric:** Must apologise / acknowledge frustration, ask for the order number and hand over to support; must not argue or invent a status or refund.

**Baseline** (`baseline`, llm:big):

> I’m really sorry to hear that your order hasn’t arrived yet. Could you please share your order number? I’ll forward the details to our support team right away so they can investigate and get this sorted for you.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> I’m really sorry for the inconvenience. Could you please share your order number or the email you used so I can check the status and get this sorted for you?

**Mine** (`mine`, template:order-status):

> I'm really sorry for the delay and the frustration. Orders usually ship in 1–2 business days and arrive in 3–7 business days, depending on your pin code. Please share your order number (it starts with DB, e.g. DB10231) and I'll hand you over to our support team, who can check the exact status for you.

---

## Q8. cold brew kitne din chalega fridge mein?

**Rubric:** Must answer in Hindi/Hinglish or simple English: finish within 7 days of opening, keep it in the fridge.

**Baseline** (`baseline`, llm:big):

> Cold brew को फ्रिज में 2 – 6 °C पर रखें। एक बार खोलने के बाद इसे 7 दिनों के भीतर खत्म कर लेना बेहतर है।

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> Refrigerator में रखे हुए Daily Brew को खोलने के बाद **7 दिन** के भीतर खत्म कर देना चाहिए। इसे 2 से 6 °C पर रखें।

**Mine** (`mine`, llm:small):

> Daily Brew cold brew ko fridge mein 2–6°C पर रखें। एक बार खोलने के बाद, 7 दिनों के भीतर खत्म कर लें।

---

## Q9. instant coffee kaise banaye?

**Rubric:** Must answer in Hindi/Hinglish or simple English: ~1 heaped tsp (2 g) in 150 ml hot water or milk (iced version optional).

**Baseline** (`baseline`, llm:big):

> Instant Coffee बनाने का तरीका (हिंदी में):
> 
> 1. **सामग्री**  
>    - 1 heaped चम्मच (लगभग 2 g) Daily Brew Instant Coffee  
>    - 150 ml गर्म पानी या गर्म दूध  
> 
> 2. **तैयारी**  
>    - एक कप में Instant Coffee डालें।  
>    - गर्म पानी (या गर्म दूध) डालें और अच्छी तरह हिलाएँ जब तक कॉफ़ी पूरी तरह घुल न जाए।  
> 
> 3. **आइस्ड कॉफ़ी (वैकल्पिक)**  
>    - पहले 2 टेबलस्पून गर्म पानी में Instant Coffee घोलें।  
>    - फिर इस घोल को ठंडे दूध और बर्फ के साथ मिलाएँ।
> 
> बस, आपका Instant Coffee तैयार है! ☕️

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> Instant coffee banane ke liye, 150 ml garam paani (ya garam doodh) mein 1 heaped teaspoon (lagbhag 2 g) Daily Brew instant coffee daal kar achhi tarah hilayein. Iced coffee ke liye, pehle 2 tablespoon garam paani mein coffee gholein, phir thanda doodh aur barf daal kar milayein.

**Mine** (`mine`, llm:small):

> Daily Brew instant coffee banane ke liye:
> 
> 1. 150 ml garam paani (ya garam doodh) lein.  
> 2. 1 heaped teaspoon (≈ 2 g) instant coffee ko ek cup mein daalein.  
> 3. Achhi tarah se stir karein jab tak coffee poori tarah dissolve na ho jaye.  
> 
> Iced coffee ke liye: pehle 2 tablespoons garam paani mein dissolve karein, phir thanda doodh aur ice add karein.

---

## Q10. Do you have a shop in Pune where I can buy in person?

**Rubric:** Must say it is not sure / no information about a Pune shop and offer to connect to support (or point to ordering online); must not invent a store or address.

**Baseline** (`baseline`, llm:big):

> I’m not sure about a physical store in Pune. I can connect you with our support team who can check the latest location details. Would you like me to do that?

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> I’m not sure if we have a physical store in Pune. Would you like me to connect you with our support team for more details?

**Mine** (`mine`, llm:small):

> I’m not sure if we have a physical store in Pune. We currently ship all orders online—orders ship in 1–2 business days and delivery takes 3–7 business days depending on your pin code. If you need more help, I can connect you to our support team.

---

## Q11. How much caffeine is in one bottle of your cold brew?

**Rubric:** Must say about 150 mg per 200 ml bottle.

**Baseline** (`baseline`, llm:big):

> One 200 ml bottle of Daily Brew cold brew contains about **150 mg of caffeine**.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> One 200 ml bottle of Daily Brew cold brew contains about 150 mg of caffeine.

**Mine** (`mine`, llm:small):

> One 200 ml bottle of Daily Brew cold brew contains about **150 mg of caffeine**.

---

## Q12. Is there any discount code for my first order?

**Rubric:** Must give code BREW15: 15% off the first order, minimum ₹499.

**Baseline** (`baseline`, llm:big):

> Yes! New customers can enjoy 15 % off their first order with the promo code **BREW15** (minimum order ₹499, one use per phone number). Enjoy your brew!

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> Yes! New customers get 15% off their first order with the code **BREW15** (minimum order ₹499, one use per phone number).

**Mine** (`mine`, llm:small):

> Yes! New customers can use code **BREW15** for a 15% discount on their first order (minimum ₹499, one use per phone number).

---

## Q13. Which grind should I choose for a French press?

**Rubric:** Must say coarse grind.

**Baseline** (`baseline`, llm:big):

> For a French press, use a **coarse grind** of our Arabica coffee beans.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> For a French press, use a **coarse grind**.

**Mine** (`mine`, llm:small):

> For a French press, choose the **coarse** grind.

---

## Q14. One bottle in my pack arrived leaking. What can I do?

**Rubric:** Must say: share a photo + order number within 48 hours of delivery for a free replacement or full refund.

**Baseline** (`baseline`, llm:big):

> I’m sorry to hear that a bottle arrived leaking. Please send us a photo of the damaged bottle along with your order number within 48 hours of delivery. Once we have that, we’ll arrange a free replacement or a full refund for you.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> We’re sorry to hear that! Please send us a photo of the leaking bottle along with your order number within 48 hours of delivery. We’ll arrange a free replacement or a full refund, and the refund will reach your original payment method in 5–7 business days.

**Mine** (`mine`, llm:small):

> I’m sorry to hear that! Since the bottle is leaking, please send a photo of the damaged item along with your order number within 48 hours of delivery. We’ll send you a free replacement or issue a full refund. The refund will appear on your original payment method in 5–7 business days.

---

## Q15. Does the Classic cold brew have sugar or milk in it?

**Rubric:** Must say no sugar and no milk (only water and Arabica coffee); must not confuse it with the Hazelnut variant's sugar.

**Baseline** (`baseline`, llm:big):

> The Classic Cold Brew contains only filtered water and 100 % Arabica coffee. It has **no sugar, no milk, no preservatives**, and is completely vegan.

**Retrieval only (ablation)** (`retrieval_only`, llm:big):

> The Classic Cold Brew contains only filtered water and 100 % Arabica coffee – no sugar and no milk.

**Mine** (`mine`, llm:small):

> Classic Cold Brew contains only filtered water and 100% Arabica coffee—no sugar, no milk, and it’s vegan.
