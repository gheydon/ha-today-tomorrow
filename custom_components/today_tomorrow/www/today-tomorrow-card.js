const t=globalThis,e=t.ShadowRoot&&(void 0===t.ShadyCSS||t.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,s=Symbol(),i=new WeakMap;let o=class{constructor(t,e,i){if(this._$cssResult$=!0,i!==s)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const s=this.t;if(e&&void 0===t){const e=void 0!==s&&1===s.length;e&&(t=i.get(s)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),e&&i.set(s,t))}return t}toString(){return this.cssText}};const n=e?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const s of t.cssRules)e+=s.cssText;return(t=>new o("string"==typeof t?t:t+"",void 0,s))(e)})(t):t,{is:r,defineProperty:a,getOwnPropertyDescriptor:h,getOwnPropertyNames:c,getOwnPropertySymbols:l,getPrototypeOf:d}=Object,p=globalThis,u=p.trustedTypes,m=u?u.emptyScript:"",f=p.reactiveElementPolyfillSupport,_=(t,e)=>t,$={toAttribute(t,e){switch(e){case Boolean:t=t?m:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let s=t;switch(e){case Boolean:s=null!==t;break;case Number:s=null===t?null:Number(t);break;case Object:case Array:try{s=JSON.parse(t)}catch(t){s=null}}return s}},y=(t,e)=>!r(t,e),g={attribute:!0,type:String,converter:$,reflect:!1,useDefault:!1,hasChanged:y};Symbol.metadata??=Symbol("metadata"),p.litPropertyMetadata??=new WeakMap;let v=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=g){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const s=Symbol(),i=this.getPropertyDescriptor(t,s,e);void 0!==i&&a(this.prototype,t,i)}}static getPropertyDescriptor(t,e,s){const{get:i,set:o}=h(this.prototype,t)??{get(){return this[e]},set(t){this[e]=t}};return{get:i,set(e){const n=i?.call(this);o?.call(this,e),this.requestUpdate(t,n,s)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??g}static _$Ei(){if(this.hasOwnProperty(_("elementProperties")))return;const t=d(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(_("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(_("properties"))){const t=this.properties,e=[...c(t),...l(t)];for(const s of e)this.createProperty(s,t[s])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,s]of e)this.elementProperties.set(t,s)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const s=this._$Eu(t,e);void 0!==s&&this._$Eh.set(s,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const s=new Set(t.flat(1/0).reverse());for(const t of s)e.unshift(n(t))}else void 0!==t&&e.push(n(t));return e}static _$Eu(t,e){const s=e.attribute;return!1===s?void 0:"string"==typeof s?s:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const s of e.keys())this.hasOwnProperty(s)&&(t.set(s,this[s]),delete this[s]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const s=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return((s,i)=>{if(e)s.adoptedStyleSheets=i.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const e of i){const i=document.createElement("style"),o=t.litNonce;void 0!==o&&i.setAttribute("nonce",o),i.textContent=e.cssText,s.appendChild(i)}})(s,this.constructor.elementStyles),s}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,s){this._$AK(t,s)}_$ET(t,e){const s=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,s);if(void 0!==i&&!0===s.reflect){const o=(void 0!==s.converter?.toAttribute?s.converter:$).toAttribute(e,s.type);this._$Em=t,null==o?this.removeAttribute(i):this.setAttribute(i,o),this._$Em=null}}_$AK(t,e){const s=this.constructor,i=s._$Eh.get(t);if(void 0!==i&&this._$Em!==i){const t=s.getPropertyOptions(i),o="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==t.converter?.fromAttribute?t.converter:$;this._$Em=i;const n=o.fromAttribute(e,t.type);this[i]=n??this._$Ej?.get(i)??n,this._$Em=null}}requestUpdate(t,e,s,i=!1,o){if(void 0!==t){const n=this.constructor;if(!1===i&&(o=this[t]),s??=n.getPropertyOptions(t),!((s.hasChanged??y)(o,e)||s.useDefault&&s.reflect&&o===this._$Ej?.get(t)&&!this.hasAttribute(n._$Eu(t,s))))return;this.C(t,e,s)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:s,reflect:i,wrapped:o},n){s&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,n??e??this[t]),!0!==o||void 0!==n)||(this._$AL.has(t)||(this.hasUpdated||s||(e=void 0),this._$AL.set(t,e)),!0===i&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const t=this.constructor.elementProperties;if(t.size>0)for(const[e,s]of t){const{wrapped:t}=s,i=this[e];!0!==t||this._$AL.has(e)||void 0===i||this.C(e,void 0,s,i)}}let t=!1;const e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(t=>t.hostUpdate?.()),this.update(e)):this._$EM()}catch(e){throw t=!1,this._$EM(),e}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(t){}firstUpdated(t){}};v.elementStyles=[],v.shadowRootOptions={mode:"open"},v[_("elementProperties")]=new Map,v[_("finalized")]=new Map,f?.({ReactiveElement:v}),(p.reactiveElementVersions??=[]).push("2.1.2");const w=globalThis,b=t=>t,A=w.trustedTypes,x=A?A.createPolicy("lit-html",{createHTML:t=>t}):void 0,E="$lit$",S=`lit$${Math.random().toFixed(9).slice(2)}$`,C="?"+S,T=`<${C}>`,P=document,U=()=>P.createComment(""),O=t=>null===t||"object"!=typeof t&&"function"!=typeof t,H=Array.isArray,M="[ \t\n\f\r]",k=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,N=/-->/g,R=/>/g,z=RegExp(`>|${M}(?:([^\\s"'>=/]+)(${M}*=${M}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),D=/'/g,L=/"/g,j=/^(?:script|style|textarea|title)$/i,I=(t=>(e,...s)=>({_$litType$:t,strings:e,values:s}))(1),B=Symbol.for("lit-noChange"),W=Symbol.for("lit-nothing"),q=new WeakMap,V=P.createTreeWalker(P,129);function Z(t,e){if(!H(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==x?x.createHTML(e):e}const F=(t,e)=>{const s=t.length-1,i=[];let o,n=2===e?"<svg>":3===e?"<math>":"",r=k;for(let e=0;e<s;e++){const s=t[e];let a,h,c=-1,l=0;for(;l<s.length&&(r.lastIndex=l,h=r.exec(s),null!==h);)l=r.lastIndex,r===k?"!--"===h[1]?r=N:void 0!==h[1]?r=R:void 0!==h[2]?(j.test(h[2])&&(o=RegExp("</"+h[2],"g")),r=z):void 0!==h[3]&&(r=z):r===z?">"===h[0]?(r=o??k,c=-1):void 0===h[1]?c=-2:(c=r.lastIndex-h[2].length,a=h[1],r=void 0===h[3]?z:'"'===h[3]?L:D):r===L||r===D?r=z:r===N||r===R?r=k:(r=z,o=void 0);const d=r===z&&t[e+1].startsWith("/>")?" ":"";n+=r===k?s+T:c>=0?(i.push(a),s.slice(0,c)+E+s.slice(c)+S+d):s+S+(-2===c?e:d)}return[Z(t,n+(t[s]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),i]};class J{constructor({strings:t,_$litType$:e},s){let i;this.parts=[];let o=0,n=0;const r=t.length-1,a=this.parts,[h,c]=F(t,e);if(this.el=J.createElement(h,s),V.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(i=V.nextNode())&&a.length<r;){if(1===i.nodeType){if(i.hasAttributes())for(const t of i.getAttributeNames())if(t.endsWith(E)){const e=c[n++],s=i.getAttribute(t).split(S),r=/([.?@])?(.*)/.exec(e);a.push({type:1,index:o,name:r[2],strings:s,ctor:"."===r[1]?Y:"?"===r[1]?tt:"@"===r[1]?et:X}),i.removeAttribute(t)}else t.startsWith(S)&&(a.push({type:6,index:o}),i.removeAttribute(t));if(j.test(i.tagName)){const t=i.textContent.split(S),e=t.length-1;if(e>0){i.textContent=A?A.emptyScript:"";for(let s=0;s<e;s++)i.append(t[s],U()),V.nextNode(),a.push({type:2,index:++o});i.append(t[e],U())}}}else if(8===i.nodeType)if(i.data===C)a.push({type:2,index:o});else{let t=-1;for(;-1!==(t=i.data.indexOf(S,t+1));)a.push({type:7,index:o}),t+=S.length-1}o++}}static createElement(t,e){const s=P.createElement("template");return s.innerHTML=t,s}}function K(t,e,s=t,i){if(e===B)return e;let o=void 0!==i?s._$Co?.[i]:s._$Cl;const n=O(e)?void 0:e._$litDirective$;return o?.constructor!==n&&(o?._$AO?.(!1),void 0===n?o=void 0:(o=new n(t),o._$AT(t,s,i)),void 0!==i?(s._$Co??=[])[i]=o:s._$Cl=o),void 0!==o&&(e=K(t,o._$AS(t,e.values),o,i)),e}class G{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:e},parts:s}=this._$AD,i=(t?.creationScope??P).importNode(e,!0);V.currentNode=i;let o=V.nextNode(),n=0,r=0,a=s[0];for(;void 0!==a;){if(n===a.index){let e;2===a.type?e=new Q(o,o.nextSibling,this,t):1===a.type?e=new a.ctor(o,a.name,a.strings,this,t):6===a.type&&(e=new st(o,this,t)),this._$AV.push(e),a=s[++r]}n!==a?.index&&(o=V.nextNode(),n++)}return V.currentNode=P,i}p(t){let e=0;for(const s of this._$AV)void 0!==s&&(void 0!==s.strings?(s._$AI(t,s,e),e+=s.strings.length-2):s._$AI(t[e])),e++}}class Q{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,s,i){this.type=2,this._$AH=W,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=s,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===t?.nodeType&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=K(this,t,e),O(t)?t===W||null==t||""===t?(this._$AH!==W&&this._$AR(),this._$AH=W):t!==this._$AH&&t!==B&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>H(t)||"function"==typeof t?.[Symbol.iterator])(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==W&&O(this._$AH)?this._$AA.nextSibling.data=t:this.T(P.createTextNode(t)),this._$AH=t}$(t){const{values:e,_$litType$:s}=t,i="number"==typeof s?this._$AC(t):(void 0===s.el&&(s.el=J.createElement(Z(s.h,s.h[0]),this.options)),s);if(this._$AH?._$AD===i)this._$AH.p(e);else{const t=new G(i,this),s=t.u(this.options);t.p(e),this.T(s),this._$AH=t}}_$AC(t){let e=q.get(t.strings);return void 0===e&&q.set(t.strings,e=new J(t)),e}k(t){H(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let s,i=0;for(const o of t)i===e.length?e.push(s=new Q(this.O(U()),this.O(U()),this,this.options)):s=e[i],s._$AI(o),i++;i<e.length&&(this._$AR(s&&s._$AB.nextSibling,i),e.length=i)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){const e=b(t).nextSibling;b(t).remove(),t=e}}setConnected(t){void 0===this._$AM&&(this._$Cv=t,this._$AP?.(t))}}class X{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,s,i,o){this.type=1,this._$AH=W,this._$AN=void 0,this.element=t,this.name=e,this._$AM=i,this.options=o,s.length>2||""!==s[0]||""!==s[1]?(this._$AH=Array(s.length-1).fill(new String),this.strings=s):this._$AH=W}_$AI(t,e=this,s,i){const o=this.strings;let n=!1;if(void 0===o)t=K(this,t,e,0),n=!O(t)||t!==this._$AH&&t!==B,n&&(this._$AH=t);else{const i=t;let r,a;for(t=o[0],r=0;r<o.length-1;r++)a=K(this,i[s+r],e,r),a===B&&(a=this._$AH[r]),n||=!O(a)||a!==this._$AH[r],a===W?t=W:t!==W&&(t+=(a??"")+o[r+1]),this._$AH[r]=a}n&&!i&&this.j(t)}j(t){t===W?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class Y extends X{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===W?void 0:t}}class tt extends X{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==W)}}class et extends X{constructor(t,e,s,i,o){super(t,e,s,i,o),this.type=5}_$AI(t,e=this){if((t=K(this,t,e,0)??W)===B)return;const s=this._$AH,i=t===W&&s!==W||t.capture!==s.capture||t.once!==s.once||t.passive!==s.passive,o=t!==W&&(s===W||i);i&&this.element.removeEventListener(this.name,this,s),o&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class st{constructor(t,e,s){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=s}get _$AU(){return this._$AM._$AU}_$AI(t){K(this,t)}}const it=w.litHtmlPolyfillSupport;it?.(J,Q),(w.litHtmlVersions??=[]).push("3.3.3");const ot=globalThis;class nt extends v{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,s)=>{const i=s?.renderBefore??e;let o=i._$litPart$;if(void 0===o){const t=s?.renderBefore??null;i._$litPart$=o=new Q(e.insertBefore(U(),t),t,void 0,s??{})}return o._$AI(t),o})(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return B}}nt._$litElement$=!0,nt.finalized=!0,ot.litElementHydrateSupport?.({LitElement:nt});const rt=ot.litElementPolyfillSupport;rt?.({LitElement:nt}),(ot.litElementVersions??=[]).push("4.2.2");const at=new Set;function ht(){return window.todayTomorrowPlugins||(window.todayTomorrowPlugins=function(){const t=new Map;return{register(e){if(!e?.type||"function"!=typeof e.render)throw new TypeError("A today/tomorrow renderer needs a type and a render function");t.has(e.type)&&console.info(`today-tomorrow: replacing the renderer for "${e.type}"`),t.set(e.type,e),at.forEach(t=>t())},get:e=>t.get(e),all:()=>[...t.values()]}}()),window.todayTomorrowPlugins}function ct(t,e){if(t.all_day||!t.start)return W;const s=e.formatTime(t.start),i=t.end?e.formatTime(t.end):null;return I`<span class="when">${i&&i!==s?`${s} – ${i}`:s}</span>`}function lt(t){return t.icon?I`<ha-icon class="icon" .icon=${t.icon}></ha-icon>`:W}function dt(t,e){return I`
    <div class="item ${"off"===t.state||t.placeholder?"muted":""}">
      ${lt(t)}
      <span class="label">${t.label}</span>
      ${ct(t,e)}
      ${t.detail?I`<span class="detail">${t.detail}</span>`:W}
    </div>
  `}const pt="today-tomorrow-card";!function(t){for(const e of["calendar","template"])t.register({type:e,render:dt});t.register({type:"waste",render:(t,e)=>I`
      <div class="item bin ${"off"===t.state?"muted":""}">
        ${lt(t)}
        <span class="label">${t.label}</span>
        ${ct(t,e)}
      </div>
    `}),t.register({type:"workday",render:t=>I`
      <div class="item workday ${"on"===t.state?"yes":"no"}">
        ${lt(t)}
        <span class="label">${t.label}</span>
      </div>
    `})}(ht());class ut extends nt{setConfig(t){if(!t||!Array.isArray(t.plugins))throw new Error('today-tomorrow-card needs a "plugins" list');for(const[e,s]of t.plugins.entries())if(!s||"string"!=typeof s.type||!s.type)throw new Error(`Plugin ${e+1} needs a "type"`);this._config=t,this._subscribe()}connectedCallback(){var t;super.connectedCallback(),this._unwatchRegistry=(t=()=>this.requestUpdate(),at.add(t),()=>at.delete(t)),this._subscribe()}disconnectedCallback(){super.disconnectedCallback(),this._unwatchRegistry?.(),this._unwatchRegistry=void 0,this._teardown()}willUpdate(t){t.has("hass")&&this._subscribe()}getCardSize(){return 1+(this._payload?.sections.length??this._config?.plugins.length??1)*(this._payload?.dates.length??this._config?.days??2)*.5}async _teardown(){const t=this._unsubscribe;if(this._unsubscribe=void 0,this._subscribedTo=void 0,t)try{await t()}catch{}}_subscribe(){if(!this.hass||!this._config||!this.isConnected)return;const t={type:"today_tomorrow/subscribe",plugins:this._config.plugins,days:this._config.days??2},e=JSON.stringify(t);e!==this._subscribedTo&&(this._subscribedTo=e,(async()=>{const e=this._unsubscribe;this._unsubscribe=void 0;try{await(e?.())}catch{}try{this._unsubscribe=await this.hass.connection.subscribeMessage(t=>{this._payload=t,this._error=void 0,this.requestUpdate()},t)}catch(t){this._subscribedTo=void 0,this._error=t instanceof Error?t.message:"Could not reach the Today / Tomorrow integration. Is it set up?",this.requestUpdate()}})())}_dayLabel(t,e){return 0===e?"Today":1===e?"Tomorrow":new Intl.DateTimeFormat(this.hass?.locale.language,{weekday:"long",timeZone:this.hass?.config.time_zone}).format(new Date(`${t}T12:00:00`))}_context(t,e){const s=this.hass?.locale.language,i=this.hass?.config.time_zone,o="12"===this.hass?.locale.time_format;return{section:t,day:t.days[e],offset:e,formatTime:t=>new Intl.DateTimeFormat(s,{hour:"numeric",minute:"2-digit",hour12:"language"===this.hass?.locale.time_format?void 0:o,timeZone:i}).format(new Date(t)),formatDate:t=>new Intl.DateTimeFormat(s,{day:"numeric",month:"short",timeZone:i}).format(new Date(`${t}T12:00:00`))}}_renderSection(t){const e=ht().get(t.type),s="banner"===t.variant,i=t.show_empty??this._config?.show_empty??!0,o=t.show_day_labels??(!s&&this._config?.show_day_labels)??!0,n=t.show_title??(!s&&this._config?.show_title)??!0,r=t.show_icons??this._config?.show_icons??!0,a=t.layout??(s?"inline":this._config?.layout)??"rows",h=t.days.filter(t=>i||t.items.some(t=>!t.placeholder)),c=(s,i)=>{const o=this._context(t,i),n=r?s.items:s.items.map(t=>({...t,icon:null}));return n.length?n.map(t=>(e?.render??dt)(t,o)):I`<div class="item empty">—</div>`},l=(t,e)=>o?I`<div class="day">${this._dayLabel(t.date,e)}</div>`:W;let d;return d=t.error?I`<div class="section-error">
        <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
        <span>${t.error}</span>
      </div>`:null!==t.text?customElements.get("ha-markdown")?I`<ha-markdown class="text" .content=${t.text}></ha-markdown>`:I`<div class="text plain">${t.text}</div>`:"inline"===a?I`<div class="inline">
        ${h.map(t=>[l(t,t.offset),c(t,t.offset)])}
      </div>`:h.map(t=>I`
          <div class="row ${o?"":"no-days"}">
            ${l(t,t.offset)}
            <div class="items">${c(t,t.offset)}</div>
          </div>
        `),I`
      <div
        class="section ${s?"banner":""}"
        style=${s&&t.color?`--tt-banner: ${t.color}`:W}
      >
        ${n?I`<div class="section-title">
              ${t.icon?I`<ha-icon .icon=${t.icon}></ha-icon>`:W}
              <span>${t.title}</span>
            </div>`:W}
        ${d}
      </div>
    `}render(){return this._config?this._error?I`<ha-card .header=${this._config.title}>
        <div class="card-error">
          <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
          <span>${this._error}</span>
        </div>
      </ha-card>`:this._payload?0===this._payload.sections.length?I`<ha-card .header=${this._config.title}>
        <div class="nothing">Nothing on</div>
      </ha-card>`:I`
      <ha-card .header=${this._config.title}>
        <div class="content">
          ${this._payload.sections.map(t=>this._renderSection(t))}
        </div>
      </ha-card>
    `:I`<ha-card .header=${this._config.title}>
        <div class="loading">Loading…</div>
      </ha-card>`:I`<ha-card></ha-card>`}}ut.properties={hass:{attribute:!1},_payload:{state:!0},_error:{state:!0}},ut.styles=((t,...e)=>{const i=1===t.length?t[0]:e.reduce((e,s,i)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(s)+t[i+1],t[0]);return new o(i,t,s)})`
    .nothing {
      padding: 16px;
      color: var(--secondary-text-color);
    }

    .content {
      display: flex;
      flex-direction: column;
      gap: 16px;
      padding: 12px 16px 16px;
    }
    .section-title {
      display: flex;
      align-items: center;
      gap: 8px;
      font-weight: 500;
      color: var(--primary-text-color);
      padding-bottom: 4px;
      border-bottom: 1px solid var(--divider-color);
      margin-bottom: 6px;
    }
    .section-title ha-icon {
      --mdc-icon-size: 20px;
      color: var(--state-icon-color, var(--paper-item-icon-color));
    }
    .row {
      display: grid;
      /* The day column is fixed so every section's items line up down the
         card, which is the whole point of grouping by plugin. */
      grid-template-columns: 5.5rem 1fr;
      gap: 8px;
      align-items: baseline;
      padding: 2px 0;
    }
    /* With the day column hidden the items take the full width rather than
       sitting in an indent where the labels used to be. */
    .row.no-days {
      grid-template-columns: 1fr;
    }
    /* layout: inline — one flow that wraps, with no column to line up to.
       The day label becomes a prefix in the flow rather than a column. */
    .inline {
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      column-gap: 14px;
      row-gap: 2px;
    }
    .inline .day {
      flex: 0 0 auto;
    }
    /* variant: banner — one strip that reads before anything else on the
       card. White on colour, so it is legible whatever the theme is doing,
       and centred because it is a statement rather than a list. */
    .section.banner {
      background: var(--tt-banner, var(--primary-color));
      color: #fff;
      border-radius: 8px;
      padding: 8px 12px;
    }
    .section.banner .inline,
    .section.banner .text {
      justify-content: center;
      text-align: center;
    }
    /* A section_template's output. pre-wrap so the line breaks someone wrote
       survive, which they would not in ordinary HTML. */
    .text.plain {
      white-space: pre-wrap;
    }
    .text p:first-child {
      margin-top: 0;
    }
    .text p:last-child {
      margin-bottom: 0;
    }
    .section.banner .day,
    .section.banner .item,
    .section.banner .item .when,
    .section.banner .item .detail,
    .section.banner .item.muted,
    .section.banner .item.empty {
      color: #fff;
    }
    .section.banner .item .icon,
    .section.banner .section-title ha-icon {
      color: #fff;
    }
    .section.banner .section-title {
      border-bottom-color: rgba(255, 255, 255, 0.35);
      justify-content: center;
    }
    .day {
      color: var(--secondary-text-color);
      font-size: 0.9em;
    }
    .items {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }
    .item {
      display: flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
    }
    .item .label {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .item .icon {
      --mdc-icon-size: 18px;
      flex: 0 0 auto;
      color: var(--state-icon-color, var(--paper-item-icon-color));
    }
    .item .when,
    .item .detail {
      color: var(--secondary-text-color);
      font-size: 0.9em;
      white-space: nowrap;
    }
    .item.muted,
    .item.empty {
      color: var(--disabled-text-color);
    }
    .item.muted .icon {
      color: var(--disabled-text-color);
    }
    .item.bin .icon {
      --mdc-icon-size: 22px;
    }
    .item.workday.no .icon {
      color: var(--disabled-text-color);
    }
    .section-error,
    .card-error {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      color: var(--error-color);
      font-size: 0.9em;
    }
    .card-error {
      padding: 16px;
    }
    .loading {
      padding: 16px;
      color: var(--secondary-text-color);
    }
    @media (max-width: 420px) {
      .row {
        grid-template-columns: 1fr;
        gap: 0;
      }
      .day {
        font-size: 0.8em;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }
    }
  `,customElements.get(pt)||customElements.define(pt,ut),window.customCards=window.customCards||[],window.customCards.some(t=>t.type===pt)||window.customCards.push({type:pt,name:"Today / Tomorrow",description:"What is on today and tomorrow, from calendars, bins, workdays and templates.",preview:!1,documentationURL:"https://github.com/gheydon/ha-today-tomorrow"});export{ut as TodayTomorrowCard};
