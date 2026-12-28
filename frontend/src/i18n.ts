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
  ta: {
    tagline: 'பணம் செலுத்தும் முன் சரிபார்க்கவும். RBI BE(A)WARE வழிகாட்டுதல்களுடன் உங்கள் மொழியில் மோசடி பாதுகாப்பு.',
    privacyBadge: 'தனியுரிமை பாதுகாப்பு · நினைவகத்தில் மட்டுமே ஆய்வு, எதுவும் சேமிக்கப்படாது',
    forwardTitle: 'சந்தேகத்திற்குரிய செய்தி, இணைப்பு, ஸ்கிரீன்ஷாட் அல்லது குரல் பதிவை உள்ளிடவும்',
    tabText: 'SMS / அரட்டை / இணைப்பு',
    tabScreenshot: 'ஸ்கிரீன்ஷாட்',
    tabAudio: 'குரல் பதிவு',
    placeholder: 'சந்தேகத்திற்குரிய SMS, வாட்ஸ்அப் செய்தி அல்லது கட்டண இணைப்பை இங்கே ஒட்டவும்...',
    alreadyPaidLabel: 'நான் ஏற்கனவே பணம் அனுப்பிவிட்டேன் அல்லது OTP பகிர்ந்துவிட்டேன் (உடனடி 1930 கோல்டன் ஹவர்)',
    checkButton: 'கவச் மூலம் சரிபார்க்கவும்',
    checkingButton: 'ஆய்வு செய்கிறது...',
    samplesLabel: 'மாதிரி செய்திகள்:',
    whyTitle: 'கவச் ஏன் எச்சரித்தது',
    doNowTitle: 'RBI வழிகாட்டுதல் — உடனடியாக செய்ய வேண்டியவை',
    rbiTitle: 'பொருந்திய RBI BE(A)WARE வழிகாட்டுதல்கள்',
    ncrpTitle: 'தயாரான 1930 & cybercrime.gov.in புகார்',
    readAloud: 'கேளுங்கள் (Read Aloud)',
    playingAudio: 'ஒலிக்கிறது...',
    copyDraft: 'புகாரை நகலெடு',
    copied: 'நகலெடுக்கப்பட்டது!',
  },
  kn: {
    tagline: 'ಪಾವತಿಸುವ ಮೊದಲು ಪರಿಶೀಲಿಸಿ. RBI BE(A)WARE ಮಾರ್ಗಸೂಚಿಗಳೊಂದಿಗೆ ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ವಂಚನೆ ರಕ್ಷಣೆ.',
    privacyBadge: 'ಗೌಪ್ಯತೆ ರಕ್ಷಣೆ · ಮೆಮೊರಿಯಲ್ಲಿ ಮಾತ್ರ ಪರಿಶೀಲನೆ, ಏನೂ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ',
    forwardTitle: 'ಅನುಮಾನಾಸ್ಪದ ಸಂದೇಶ, ಲಿಂಕ್, ಸ್ಕ್ರೀನ್‌ಶಾಟ್ ಅಥವಾ ಧ್ವನಿ ಸಂದೇಶವನ್ನು ನೀಡಿ',
    tabText: 'SMS / ಚಾಟ್ / ಲಿಂಕ್',
    tabScreenshot: 'ಸ್ಕ್ರೀನ್‌ಶಾಟ್',
    tabAudio: 'ಧ್ವನಿ ಸಂದೇಶ',
    placeholder: 'ಅನುಮಾನಾಸ್ಪದ SMS, ವಾಟ್ಸಾಪ್ ಸಂದೇಶ ಅಥವಾ ಪಾವತಿ ಲಿಂಕ್ ಇಲ್ಲಿ ಪೇಸ್ಟ್ ಮಾಡಿ...',
    alreadyPaidLabel: 'ನಾನು ಈಗಾಗಲೇ ಹಣ ಕಳುಹಿಸಿದ್ದೇನೆ ಅಥವಾ OTP ಹಂಚಿಕೊಂಡಿದ್ದೇನೆ (ತುರ್ತು 1930 ಗೋಲ್ಡನ್ ಅವರ್)',
    checkButton: 'ಕವಚ್‌ನಿಂದ ಪರಿಶೀಲಿಸಿ',
    checkingButton: 'ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ...',
    samplesLabel: 'ಮಾದರಿ ಸಂದೇಶಗಳು:',
    whyTitle: 'ಕವಚ್ ಏಕೆ ಎಚ್ಚರಿಸಿದೆ',
    doNowTitle: 'RBI ಸೂಚನೆ — ಈಗಲೇ ಏನು ಮಾಡಬೇಕು',
    rbiTitle: 'ಹೊಂದಿಕೆಯಾದ RBI BE(A)WARE ಮಾರ್ಗಸೂಚಿಗಳು',
    ncrpTitle: 'ಸಿದ್ಧವಾದ 1930 & cybercrime.gov.in ದೂರು',
    readAloud: 'ಕೇಳಿಸಿ (Read Aloud)',
    playingAudio: 'ಪ್ಲೇ ಆಗುತ್ತಿದೆ...',
    copyDraft: 'ದೂರು ಕಾಪಿ ಮಾಡಿ',
    copied: 'ಕಾಪಿ ಆಯಿತು!',
  },
  ml: {
    tagline: 'പണം നൽകുന്നതിന് മുമ്പ് പരിശോധിക്കുക. RBI BE(A)WARE മാർഗ്ഗനിർദ്ദേശങ്ങളോടെ നിങ്ങളുടെ ഭാഷയിൽ തട്ടിപ്പ് സുരക്ഷ.',
    privacyBadge: 'സ്വകാര്യത സുരക്ഷിതം · മെമ്മറിയിൽ മാത്രം പരിശോധന, ഒന്നും സൂക്ഷിക്കില്ല',
    forwardTitle: 'സംശയാസ്പദമായ സന്ദേശം, ലിങ്ക്, സ്ക്രീൻഷോട്ട് അല്ലെങ്കിൽ വോയ്സ് നോട്ട് നൽകുക',
    tabText: 'SMS / ചാറ്റ് / ലിങ്ക്',
    tabScreenshot: 'സ്ക്രീൻഷോട്ട്',
    tabAudio: 'വോയ്സ് നോട്ട്',
    placeholder: 'സംശയാസ്പദമായ SMS, വാട്സാപ്പ് സന്ദേശം അല്ലെങ്കിൽ പേയ്മെന്റ് ലിങ്ക് ഇവിടെ പേസ്റ്റ് ചെയ്യുക...',
    alreadyPaidLabel: 'ഞാൻ ഇതിനകം പണം അയച്ചു അല്ലെങ്കിൽ OTP പങ്കിട്ടു (അടിയന്തര 1930 ഗോൾഡൻ അവർ)',
    checkButton: 'കവച് ഉപയോഗിച്ച് പരിശോധിക്കുക',
    checkingButton: 'പരിശോധിക്കുന്നു...',
    samplesLabel: 'മാതൃകാ സന്ദേശങ്ങൾ:',
    whyTitle: 'കവച് മുന്നറിയിപ്പ് നൽകിയതിന്റെ കാരണം',
    doNowTitle: 'RBI നിർദ്ദേശം — ഉടൻ ചെയ്യേണ്ടത്',
    rbiTitle: 'ബന്ധപ്പെട്ട RBI BE(A)WARE മാർഗ്ഗനിർദ്ദേശങ്ങൾ',
    ncrpTitle: 'തയ്യാറാക്കിയ 1930 & cybercrime.gov.in പരാതി',
    readAloud: 'കേൾക്കുക (Read Aloud)',
    playingAudio: 'പ്ലേ ചെയ്യുന്നു...',
    copyDraft: 'പരാതി കോപ്പി ചെയ്യുക',
    copied: 'കോപ്പി ചെയ്തു!',
  },
  bn: {
    tagline: 'পেমেন্ট করার আগে যাচাই করুন। RBI BE(A)WARE নির্দেশিকা অনুযায়ী আপনার ভাষায় প্রতারণা সুরক্ষা।',
    privacyBadge: 'গোপনীয়তা সুরক্ষিত · শুধু মেমরিতেই যাচাই, কোনো তথ্য সংরক্ষণ করা হয় না',
    forwardTitle: 'সন্দেহজনক বার্তা, লিঙ্ক, স্ক্রিনশট বা ভয়েস নোট দিন',
    tabText: 'SMS / চ্যাট / লিঙ্ক',
    tabScreenshot: 'স্ক্রিনশট',
    tabAudio: 'ভয়েস নোট',
    placeholder: 'সন্দেহজনক SMS, হোয়াটসঅ্যাপ বার্তা বা পেমেন্ট লিঙ্ক এখানে পেস্ট করুন...',
    alreadyPaidLabel: 'আমি ইতিমধ্যেই টাকা পাঠিয়েছি বা OTP শেয়ার করেছি (জরুরি 1930 গোল্ডেন আওয়ার)',
    checkButton: 'কবচ দিয়ে যাচাই করুন',
    checkingButton: 'যাচাই করা হচ্ছে...',
    samplesLabel: 'নমুনা বার্তা:',
    whyTitle: 'কবচ কেন সতর্ক করেছে',
    doNowTitle: 'RBI নির্দেশনা — এখনই কী করবেন',
    rbiTitle: 'সংশ্লিষ্ট RBI BE(A)WARE নির্দেশিকা',
    ncrpTitle: 'প্রস্তুত 1930 ও cybercrime.gov.in অভিযোগ',
    readAloud: 'শুনুন (Read Aloud)',
    playingAudio: 'চলছে...',
    copyDraft: 'অভিযোগ কপি করুন',
    copied: 'কপি হয়েছে!',
  },
  mr: {
    tagline: 'पेमेंट करण्यापूर्वी तपासा. RBI BE(A)WARE मार्गदर्शक तत्त्वांनुसार तुमच्या भाषेत फसवणूक संरक्षण.',
    privacyBadge: 'गोपनीयता सुरक्षित · फक्त मेमरीमध्ये तपासणी, काहीही सेव्ह केले जात नाही',
    forwardTitle: 'संशयास्पद संदेश, लिंक, स्क्रीनशॉट किंवा व्हॉइस नोट येथे द्या',
    tabText: 'SMS / चॅट / लिंक',
    tabScreenshot: 'स्क्रीनशॉट',
    tabAudio: 'व्हॉइस नोट',
    placeholder: 'संशयास्पद SMS, व्हॉट्सअॅप संदेश किंवा पेमेंट लिंक येथे पेस्ट करा...',
    alreadyPaidLabel: 'मी आधीच पैसे पाठवले आहेत किंवा OTP शेअर केला आहे (तात्काळ 1930 गोल्डन अवर)',
    checkButton: 'कवचने तपासा',
    checkingButton: 'तपासत आहे...',
    samplesLabel: 'नमुना संदेश:',
    whyTitle: 'कवचने हा इशारा का दिला',
    doNowTitle: 'RBI सूचना — आत्ता काय करावे',
    rbiTitle: 'संबंधित RBI BE(A)WARE मार्गदर्शक तत्त्वे',
    ncrpTitle: 'तयार 1930 आणि cybercrime.gov.in तक्रार',
    readAloud: 'ऐका (Read Aloud)',
    playingAudio: 'सुरू आहे...',
    copyDraft: 'तक्रार कॉपी करा',
    copied: 'कॉपी झाले!',
  },
  gu: {
    tagline: 'ચુકવણી કરતા પહેલા તપાસો. RBI BE(A)WARE માર્ગદર્શિકા મુજબ તમારી ભાષામાં છેતરપિંડી સામે સુરક્ષા.',
    privacyBadge: 'ગોપનીયતા સુરક્ષિત · માત્ર મેમરીમાં તપાસ, કંઈ પણ સેવ થતું નથી',
    forwardTitle: 'શંકાસ્પદ સંદેશ, લિંક, સ્ક્રીનશોટ અથવા વોઇસ નોટ અહીં મૂકો',
    tabText: 'SMS / ચેટ / લિંક',
    tabScreenshot: 'સ્ક્રીનશોટ',
    tabAudio: 'વોઇસ નોટ',
    placeholder: 'શંકાસ્પદ SMS, વોટ્સએપ સંદેશ અથવા પેમેન્ટ લિંક અહીં પેસ્ટ કરો...',
    alreadyPaidLabel: 'મેં પહેલેથી પૈસા મોકલી દીધા છે અથવા OTP શેર કર્યો છે (તાત્કાલિક 1930 ગોલ્ડન અવર)',
    checkButton: 'કવચ વડે તપાસો',
    checkingButton: 'તપાસ થઈ રહી છે...',
    samplesLabel: 'નમૂનાના સંદેશાઓ:',
    whyTitle: 'કવચે શા માટે ચેતવણી આપી',
    doNowTitle: 'RBI સૂચના — અત્યારે શું કરવું',
    rbiTitle: 'સંબંધિત RBI BE(A)WARE માર્ગદર્શિકા',
    ncrpTitle: 'તૈયાર 1930 અને cybercrime.gov.in ફરિયાદ',
    readAloud: 'સાંભળો (Read Aloud)',
    playingAudio: 'ચાલી રહ્યું છે...',
    copyDraft: 'ફરિયાદ કોપી કરો',
    copied: 'કોપી થયું!',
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
