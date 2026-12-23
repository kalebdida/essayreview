/** Chrome offers once to put MARGIN on the phone, maybe before the page's own code is there. This runs in the page's head (app/layout.tsx) and keeps the offer
 *  until somebody wants it (components/install.tsx). */
export const KEEP_OFFER = 'addEventListener("beforeinstallprompt",function(e){e.preventDefault();self.installOffer=e;dispatchEvent(new Event("install-offer"))})';
