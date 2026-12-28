export interface LanguageOption {
  code: string
  label: string
  native: string
}

export const LANGUAGES: LanguageOption[] = [
  { code: 'en', label: 'English', native: 'English' },
  { code: 'hi', label: 'Hindi', native: 'हिन्दी' },
  { code: 'te', label: 'Telugu', native: 'తెలుగు' },
  { code: 'ta', label: 'Tamil', native: 'தமிழ்' },
  { code: 'kn', label: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'ml', label: 'Malayalam', native: 'മലയാളം' },
  { code: 'bn', label: 'Bengali', native: 'বাংলা' },
  { code: 'mr', label: 'Marathi', native: 'मराठी' },
  { code: 'gu', label: 'Gujarati', native: 'ગુજરાતી' },
]

export interface UiStrings {
  tagline: string
  privacyBadge: string
  forwardTitle: string
  tabText: string
  tabScreenshot: string
  tabAudio: string
  placeholder: string
  alreadyPaidLabel: string
  checkButton: string
  checkingButton: string
  samplesLabel: string
  whyTitle: string
  doNowTitle: string
  rbiTitle: string
  ncrpTitle: string
  readAloud: string
  playingAudio: string
  copyDraft: string
  copied: string
}

const STRINGS: Record<string, UiStrings> = {
  en: {
    tagline: 'Check before you pay. RBI BE(A)WARE-aligned scam shield in your own language.',
    privacyBadge: 'Privacy by design · Processed in memory, nothing stored',
    forwardTitle: 'Forward or paste the suspicious message',
    tabText: 'SMS / Chat / Link',
    tabScreenshot: 'Screenshot',
    tabAudio: 'Voice Note',
    placeholder: 'Paste SMS, WhatsApp forward, UPI message, or payment link here...',
    alreadyPaidLabel: 'I already transferred money or shared an OTP (Prioritize 1930 Golden Hour)',
    checkButton: 'Check with Kavach',
    checkingButton: 'Analyzing...',
    samplesLabel: 'Try real Indian examples:',
    whyTitle: 'Why Kavach flagged this',
    doNowTitle: 'Proactive RBI Response — Do Now',
    rbiTitle: 'Matched RBI BE(A)WARE Guidelines',
    ncrpTitle: 'Pre-filled 1930 & cybercrime.gov.in Complaint',
    readAloud: 'Read Aloud',
    playingAudio: 'Playing...',
    copyDraft: 'Copy Complaint Draft',
    copied: 'Copied!',
  },
  hi: {
    tagline: 'भुगतान से पहले जांचें। RBI BE(A)WARE के अनुसार अपनी भाषा में स्कैम सुरक्षा।',
    privacyBadge: 'गोपनीयता सुरक्षित · केवल मेमोरी में जांच, कुछ भी सेव नहीं होता',
    forwardTitle: 'संदिग्ध संदेश, लिंक, स्क्रीनशॉट या वॉइस नोट यहाँ डालें',
    tabText: 'SMS / चैट / लिंक',
    tabScreenshot: 'स्क्रीनशॉट',
    tabAudio: 'वॉइस नोट',
    placeholder: 'संदिग्ध SMS, व्हाट्सएप संदेश या पेमेंट लिंक यहाँ पेस्ट करें...',
    alreadyPaidLabel: 'मैंने पहले ही पैसे भेज दिए हैं या OTP साझा कर दिया है (तुरंत 1930 गोल्डन आवर सहायता)',
    checkButton: 'कवच से जांचें',
    checkingButton: 'जांच हो रही है...',
    samplesLabel: 'उदाहरण आज़माएं:',
    whyTitle: 'कवच ने यह क्यों बताया',
    doNowTitle: 'RBI निर्देश — अभी क्या करें',
    rbiTitle: 'संबंधित RBI BE(A)WARE दिशानिर्देश',
    ncrpTitle: '1930 और cybercrime.gov.in शिकायत ड्राफ्ट',
    readAloud: 'सुनें (Read Aloud)',
    playingAudio: 'चल रहा है...',
    copyDraft: 'शिकायत कॉपी करें',
    copied: 'कॉपी हो गया!',
  },
  te: {
    tagline: 'చెల్లించే ముందు తనిఖీ చేయండి. RBI BE(A)WARE మార్గదర్శకాలతో మీ భాషలో స్కామ్ రక్షణ.',
    privacyBadge: 'గోప్యత రక్షణ · మెమరీలోనే పరిశీలన, ఏదీ సేవ్ చేయబడదు',
    forwardTitle: 'అనుమానాస్పద సందేశం, లింక్, స్క్రీన్‌షాట్ లేదా వాయిస్ నోట్ ఇవ్వండి',
    tabText: 'SMS / చాట్ / లింక్',
    tabScreenshot: 'స్క్రీన్‌షాట్',
    tabAudio: 'వాయిస్ నోట్',
    placeholder: 'అనుమానాస్పద SMS, వాట్సాప్ మెసేజ్ లేదా పేమెంట్ లింక్ ఇక్కడ పేస్ట్ చేయండి...',
    alreadyPaidLabel: 'నేను ఇప్పటికే డబ్బు పంపాను లేదా OTP చెప్పాను (వెంటనే 1930 గోల్డెన్ అవర్)',
    checkButton: 'కవచ్‌తో తనిఖీ చేయండి',
    checkingButton: 'పరిశీలిస్తోంది...',
    samplesLabel: 'నమూనా సందేశాలు:',
    whyTitle: 'కవచ్ ఎందుకు హెచ్చరించింది',
    doNowTitle: 'RBI సూచన — వెంటనే ఏమి చేయాలి',
    rbiTitle: 'సరిపోలిన RBI BE(A)WARE మార్గదర్శకాలు',
    ncrpTitle: 'సిద్ధమైన 1930 & cybercrime.gov.in ఫిర్యాదు',
    readAloud: 'వినండి (Read Aloud)',
    playingAudio: 'వినిపిస్తోంది...',
    copyDraft: 'ఫిర్యాదు కాపీ చేయండి',
    copied: 'కాపీ అయింది!',
  },
}

export function getUiStrings(lang: string): UiStrings {
  return STRINGS[lang] ?? STRINGS.en
}

export interface SampleMessage {
  label: string
  langTag: string
  text: string
}

export const SAMPLE_MESSAGES: SampleMessage[] = [
  {
    label: 'Electricity Disconnect',
    langTag: 'EN',
    text: 'Dear customer, your electricity will be disconnected tonight at 9:30 PM because previous month bill was not updated. Call electricity officer 9876543210 immediately.',
  },
  {
    label: 'SBI KYC Phishing',
    langTag: 'HI',
    text: 'आपका SBI खाता आज रात ब्लॉक हो जाएगा। तुरंत PAN और KYC अपडेट करें: http://sbi-kyc-update.xyz/verify',
  },
  {
    label: 'UPI Cashback Trap',
    langTag: 'TE',
    text: 'మీకు ₹5,000 క్యాష్‌బ్యాక్ వచ్చింది! డబ్బు పొందడానికి యూపీఐ పిన్ ఎంటర్ చేయండి లేదా క్యూఆర్ కోడ్ స్కాన్ చేయండి. UPI: reward@okaxis',
  },
  {
    label: 'Digital Arrest (CBI)',
    langTag: 'Hinglish',
    text: 'CBI officer speaking: aapke Aadhaar par FedEx parcel mein illegal drugs mile hain. Digital arrest warrant issue hua hai, turant video call par aaiye ya 9123456789 par call karein.',
  },
  {
    label: 'Genuine Bank OTP',
    langTag: 'SAFE',
    text: 'Your HDFC Bank OTP for Rs 450 at Swiggy is 482910. DO NOT share this OTP with anyone including bank staff.',
  },
]
