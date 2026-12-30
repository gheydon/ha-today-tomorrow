const t=globalThis,e=t.ShadowRoot&&(void 0===t.ShadyCSS||t.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,i=Symbol(),o=new WeakMap;let n=class{constructor(t,e,o){if(this._$cssResult$=!0,o!==i)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o;const i=this.t;if(e&&void 0===t){const e=void 0!==i&&1===i.length;e&&(t=o.get(i)),void 0===t&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),e&&o.set(i,t))}return t}toString(){return this.cssText}};const s=(t,...e)=>{const o=1===t.length?t[0]:e.reduce((e,i,o)=>e+(t=>{if(!0===t._$cssResult$)return t.cssText;if("number"==typeof t)return t;throw Error("Value passed to 'css' function must be a 'css' function result: "+t+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+t[o+1],t[0]);return new n(o,t,i)},r=e?t=>t:t=>t instanceof CSSStyleSheet?(t=>{let e="";for(const i of t.cssRules)e+=i.cssText;return(t=>new n("string"==typeof t?t:t+"",void 0,i))(e)})(t):t,{is:a,defineProperty:l,getOwnPropertyDescriptor:c,getOwnPropertyNames:d,getOwnPropertySymbols:h,getPrototypeOf:p}=Object,u=globalThis,m=u.trustedTypes,f=m?m.emptyScript:"",g=u.reactiveElementPolyfillSupport,y=(t,e)=>t,_={toAttribute(t,e){switch(e){case Boolean:t=t?f:null;break;case Object:case Array:t=null==t?t:JSON.stringify(t)}return t},fromAttribute(t,e){let i=t;switch(e){case Boolean:i=null!==t;break;case Number:i=null===t?null:Number(t);break;case Object:case Array:try{i=JSON.parse(t)}catch(t){i=null}}return i}},b=(t,e)=>!a(t,e),v={attribute:!0,type:String,converter:_,reflect:!1,useDefault:!1,hasChanged:b};Symbol.metadata??=Symbol("metadata"),u.litPropertyMetadata??=new WeakMap;let $=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=v){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){const i=Symbol(),o=this.getPropertyDescriptor(t,i,e);void 0!==o&&l(this.prototype,t,o)}}static getPropertyDescriptor(t,e,i){const{get:o,set:n}=c(this.prototype,t)??{get(){return this[e]},set(t){this[e]=t}};return{get:o,set(e){const s=o?.call(this);n?.call(this,e),this.requestUpdate(t,s,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??v}static _$Ei(){if(this.hasOwnProperty(y("elementProperties")))return;const t=p(this);t.finalize(),void 0!==t.l&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(y("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(y("properties"))){const t=this.properties,e=[...d(t),...h(t)];for(const i of e)this.createProperty(i,t[i])}const t=this[Symbol.metadata];if(null!==t){const e=litPropertyMetadata.get(t);if(void 0!==e)for(const[t,i]of e)this.elementProperties.set(t,i)}this._$Eh=new Map;for(const[t,e]of this.elementProperties){const i=this._$Eu(t,e);void 0!==i&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){const e=[];if(Array.isArray(t)){const i=new Set(t.flat(1/0).reverse());for(const t of i)e.unshift(r(t))}else void 0!==t&&e.push(r(t));return e}static _$Eu(t,e){const i=e.attribute;return!1===i?void 0:"string"==typeof i?i:"string"==typeof t?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),void 0!==this.renderRoot&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){const t=new Map,e=this.constructor.elementProperties;for(const i of e.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t)}createRenderRoot(){const i=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return((i,o)=>{if(e)i.adoptedStyleSheets=o.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(const e of o){const o=document.createElement("style"),n=t.litNonce;void 0!==n&&o.setAttribute("nonce",n),o.textContent=e.cssText,i.appendChild(o)}})(i,this.constructor.elementStyles),i}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,i){this._$AK(t,i)}_$ET(t,e){const i=this.constructor.elementProperties.get(t),o=this.constructor._$Eu(t,i);if(void 0!==o&&!0===i.reflect){const n=(void 0!==i.converter?.toAttribute?i.converter:_).toAttribute(e,i.type);this._$Em=t,null==n?this.removeAttribute(o):this.setAttribute(o,n),this._$Em=null}}_$AK(t,e){const i=this.constructor,o=i._$Eh.get(t);if(void 0!==o&&this._$Em!==o){const t=i.getPropertyOptions(o),n="function"==typeof t.converter?{fromAttribute:t.converter}:void 0!==t.converter?.fromAttribute?t.converter:_;this._$Em=o;const s=n.fromAttribute(e,t.type);this[o]=s??this._$Ej?.get(o)??s,this._$Em=null}}requestUpdate(t,e,i,o=!1,n){if(void 0!==t){const s=this.constructor;if(!1===o&&(n=this[t]),i??=s.getPropertyOptions(t),!((i.hasChanged??b)(n,e)||i.useDefault&&i.reflect&&n===this._$Ej?.get(t)&&!this.hasAttribute(s._$Eu(t,i))))return;this.C(t,e,i)}!1===this.isUpdatePending&&(this._$ES=this._$EP())}C(t,e,{useDefault:i,reflect:o,wrapped:n},s){i&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,s??e??this[t]),!0!==n||void 0!==s)||(this._$AL.has(t)||(this.hasUpdated||i||(e=void 0),this._$AL.set(t,e)),!0===o&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}const t=this.scheduleUpdate();return null!=t&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(const[t,e]of this._$Ep)this[t]=e;this._$Ep=void 0}const t=this.constructor.elementProperties;if(t.size>0)for(const[e,i]of t){const{wrapped:t}=i,o=this[e];!0!==t||this._$AL.has(e)||void 0===o||this.C(e,void 0,i,o)}}let t=!1;const e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(t=>t.hostUpdate?.()),this.update(e)):this._$EM()}catch(e){throw t=!1,this._$EM(),e}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(t){}firstUpdated(t){}};$.elementStyles=[],$.shadowRootOptions={mode:"open"},$[y("elementProperties")]=new Map,$[y("finalized")]=new Map,g?.({ReactiveElement:$}),(u.reactiveElementVersions??=[]).push("2.1.2");const w=globalThis,x=t=>t,A=w.trustedTypes,k=A?A.createPolicy("lit-html",{createHTML:t=>t}):void 0,S="$lit$",E=`lit$${Math.random().toFixed(9).slice(2)}$`,C="?"+E,T=`<${C}>`,P=document,M=()=>P.createComment(""),U=t=>null===t||"object"!=typeof t&&"function"!=typeof t,D=Array.isArray,z="[ \t\n\f\r]",O=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,R=/-->/g,H=/>/g,N=RegExp(`>|${z}(?:([^\\s"'>=/]+)(${z}*=${z}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`,"g"),L=/'/g,I=/"/g,j=/^(?:script|style|textarea|title)$/i,B=(t=>(e,...i)=>({_$litType$:t,strings:e,values:i}))(1),W=Symbol.for("lit-noChange"),q=Symbol.for("lit-nothing"),F=new WeakMap,Y=P.createTreeWalker(P,129);function V(t,e){if(!D(t)||!t.hasOwnProperty("raw"))throw Error("invalid template strings array");return void 0!==k?k.createHTML(e):e}const Z=(t,e)=>{const i=t.length-1,o=[];let n,s=2===e?"<svg>":3===e?"<math>":"",r=O;for(let e=0;e<i;e++){const i=t[e];let a,l,c=-1,d=0;for(;d<i.length&&(r.lastIndex=d,l=r.exec(i),null!==l);)d=r.lastIndex,r===O?"!--"===l[1]?r=R:void 0!==l[1]?r=H:void 0!==l[2]?(j.test(l[2])&&(n=RegExp("</"+l[2],"g")),r=N):void 0!==l[3]&&(r=N):r===N?">"===l[0]?(r=n??O,c=-1):void 0===l[1]?c=-2:(c=r.lastIndex-l[2].length,a=l[1],r=void 0===l[3]?N:'"'===l[3]?I:L):r===I||r===L?r=N:r===R||r===H?r=O:(r=N,n=void 0);const h=r===N&&t[e+1].startsWith("/>")?" ":"";s+=r===O?i+T:c>=0?(o.push(a),i.slice(0,c)+S+i.slice(c)+E+h):i+E+(-2===c?e:h)}return[V(t,s+(t[i]||"<?>")+(2===e?"</svg>":3===e?"</math>":"")),o]};class J{constructor({strings:t,_$litType$:e},i){let o;this.parts=[];let n=0,s=0;const r=t.length-1,a=this.parts,[l,c]=Z(t,e);if(this.el=J.createElement(l,i),Y.currentNode=this.el.content,2===e||3===e){const t=this.el.content.firstChild;t.replaceWith(...t.childNodes)}for(;null!==(o=Y.nextNode())&&a.length<r;){if(1===o.nodeType){if(o.hasAttributes())for(const t of o.getAttributeNames())if(t.endsWith(S)){const e=c[s++],i=o.getAttribute(t).split(E),r=/([.?@])?(.*)/.exec(e);a.push({type:1,index:n,name:r[2],strings:i,ctor:"."===r[1]?tt:"?"===r[1]?et:"@"===r[1]?it:X}),o.removeAttribute(t)}else t.startsWith(E)&&(a.push({type:6,index:n}),o.removeAttribute(t));if(j.test(o.tagName)){const t=o.textContent.split(E),e=t.length-1;if(e>0){o.textContent=A?A.emptyScript:"";for(let i=0;i<e;i++)o.append(t[i],M()),Y.nextNode(),a.push({type:2,index:++n});o.append(t[e],M())}}}else if(8===o.nodeType)if(o.data===C)a.push({type:2,index:n});else{let t=-1;for(;-1!==(t=o.data.indexOf(E,t+1));)a.push({type:7,index:n}),t+=E.length-1}n++}}static createElement(t,e){const i=P.createElement("template");return i.innerHTML=t,i}}function K(t,e,i=t,o){if(e===W)return e;let n=void 0!==o?i._$Co?.[o]:i._$Cl;const s=U(e)?void 0:e._$litDirective$;return n?.constructor!==s&&(n?._$AO?.(!1),void 0===s?n=void 0:(n=new s(t),n._$AT(t,i,o)),void 0!==o?(i._$Co??=[])[o]=n:i._$Cl=n),void 0!==n&&(e=K(t,n._$AS(t,e.values),n,o)),e}class G{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){const{el:{content:e},parts:i}=this._$AD,o=(t?.creationScope??P).importNode(e,!0);Y.currentNode=o;let n=Y.nextNode(),s=0,r=0,a=i[0];for(;void 0!==a;){if(s===a.index){let e;2===a.type?e=new Q(n,n.nextSibling,this,t):1===a.type?e=new a.ctor(n,a.name,a.strings,this,t):6===a.type&&(e=new ot(n,this,t)),this._$AV.push(e),a=i[++r]}s!==a?.index&&(n=Y.nextNode(),s++)}return Y.currentNode=P,o}p(t){let e=0;for(const i of this._$AV)void 0!==i&&(void 0!==i.strings?(i._$AI(t,i,e),e+=i.strings.length-2):i._$AI(t[e])),e++}}class Q{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,i,o){this.type=2,this._$AH=q,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=i,this.options=o,this._$Cv=o?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode;const e=this._$AM;return void 0!==e&&11===t?.nodeType&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=K(this,t,e),U(t)?t===q||null==t||""===t?(this._$AH!==q&&this._$AR(),this._$AH=q):t!==this._$AH&&t!==W&&this._(t):void 0!==t._$litType$?this.$(t):void 0!==t.nodeType?this.T(t):(t=>D(t)||"function"==typeof t?.[Symbol.iterator])(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==q&&U(this._$AH)?this._$AA.nextSibling.data=t:this.T(P.createTextNode(t)),this._$AH=t}$(t){const{values:e,_$litType$:i}=t,o="number"==typeof i?this._$AC(t):(void 0===i.el&&(i.el=J.createElement(V(i.h,i.h[0]),this.options)),i);if(this._$AH?._$AD===o)this._$AH.p(e);else{const t=new G(o,this),i=t.u(this.options);t.p(e),this.T(i),this._$AH=t}}_$AC(t){let e=F.get(t.strings);return void 0===e&&F.set(t.strings,e=new J(t)),e}k(t){D(this._$AH)||(this._$AH=[],this._$AR());const e=this._$AH;let i,o=0;for(const n of t)o===e.length?e.push(i=new Q(this.O(M()),this.O(M()),this,this.options)):i=e[o],i._$AI(n),o++;o<e.length&&(this._$AR(i&&i._$AB.nextSibling,o),e.length=o)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){const e=x(t).nextSibling;x(t).remove(),t=e}}setConnected(t){void 0===this._$AM&&(this._$Cv=t,this._$AP?.(t))}}class X{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,i,o,n){this.type=1,this._$AH=q,this._$AN=void 0,this.element=t,this.name=e,this._$AM=o,this.options=n,i.length>2||""!==i[0]||""!==i[1]?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=q}_$AI(t,e=this,i,o){const n=this.strings;let s=!1;if(void 0===n)t=K(this,t,e,0),s=!U(t)||t!==this._$AH&&t!==W,s&&(this._$AH=t);else{const o=t;let r,a;for(t=n[0],r=0;r<n.length-1;r++)a=K(this,o[i+r],e,r),a===W&&(a=this._$AH[r]),s||=!U(a)||a!==this._$AH[r],a===q?t=q:t!==q&&(t+=(a??"")+n[r+1]),this._$AH[r]=a}s&&!o&&this.j(t)}j(t){t===q?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}}class tt extends X{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===q?void 0:t}}class et extends X{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==q)}}class it extends X{constructor(t,e,i,o,n){super(t,e,i,o,n),this.type=5}_$AI(t,e=this){if((t=K(this,t,e,0)??q)===W)return;const i=this._$AH,o=t===q&&i!==q||t.capture!==i.capture||t.once!==i.once||t.passive!==i.passive,n=t!==q&&(i===q||o);o&&this.element.removeEventListener(this.name,this,i),n&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){"function"==typeof this._$AH?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}}class ot{constructor(t,e,i){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(t){K(this,t)}}const nt=w.litHtmlPolyfillSupport;nt?.(J,Q),(w.litHtmlVersions??=[]).push("3.3.3");const st=globalThis;class rt extends ${constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){const t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){const e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=((t,e,i)=>{const o=i?.renderBefore??e;let n=o._$litPart$;if(void 0===n){const t=i?.renderBefore??null;o._$litPart$=n=new Q(e.insertBefore(M(),t),t,void 0,i??{})}return n._$AI(t),n})(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return W}}rt._$litElement$=!0,rt.finalized=!0,st.litElementHydrateSupport?.({LitElement:rt});const at=st.litElementPolyfillSupport;at?.({LitElement:rt}),(st.litElementVersions??=[]).push("4.2.2");const lt=new Set;function ct(){return window.todayTomorrowPlugins||(window.todayTomorrowPlugins=function(){const t=new Map;return{register(e){if(!e?.type||"function"!=typeof e.render)throw new TypeError("A today/tomorrow renderer needs a type and a render function");t.has(e.type)&&console.info(`today-tomorrow: replacing the renderer for "${e.type}"`),t.set(e.type,e),lt.forEach(t=>t())},get:e=>t.get(e),all:()=>[...t.values()]}}()),window.todayTomorrowPlugins}const dt=[{name:"title",selector:{text:{}}},{name:"days",selector:{number:{min:1,max:7,mode:"box"}}},{name:"offset",selector:{number:{min:-365,max:365,mode:"box"}}}],ht=[{name:"show_empty",selector:{boolean:{}}},{name:"show_day_labels",selector:{boolean:{}}},{name:"show_title",selector:{boolean:{}}},{name:"show_icons",selector:{boolean:{}}},{name:"layout",selector:{select:{mode:"dropdown",options:["rows","inline"]}}}],pt=[{name:"title",selector:{text:{}}},{name:"icon",selector:{icon:{}}},...ht,{name:"variant",selector:{select:{mode:"dropdown",options:["plain","banner"]}}},{name:"color",selector:{text:{}}},{name:"hide_when_empty",selector:{boolean:{}}},{name:"days",selector:{number:{min:1,max:7,mode:"box"}}}],ut=[{name:"item_template",selector:{template:{}}},{name:"item_detail_template",selector:{template:{}}},{name:"item_icon_template",selector:{template:{}}},{name:"section_template",selector:{template:{}}}],mt={title:"Title",icon:"Icon",days:"Days to show",offset:"Start this many days from today",min:"Furthest back it will go",max:"Furthest forward it will go",step:"Days moved per press",show_label:"Show which day it is on",show_today:"Add a Today button",today_label:"What that button says",show_empty:"Show days with nothing on",show_day_labels:"Show the day column",show_title:"Show the heading",show_icons:"Show icons",layout:"Layout",variant:"Style",color:"Banner colour",hide_when_empty:"Hide when nothing is on",entity:"Calendar",limit:"Most events per day",all_day:"Include all-day events",timed:"Include events with times",tomorrow_before:"Also show the next day's events starting before",empty_label:"Text when nothing is collected",working_label:"Text when it is on",off_label:"Text when it is not",working_icon:"Icon when it is on",off_icon:"Icon when it is not",show_off:"Say so on the days it is not",template:"Template",detail:"Secondary text",icon_template:"Icon template",hide_empty:"Hide when it renders blank",item_template:"Reword each item",item_detail_template:"Reword the secondary text",item_icon_template:"Replace each icon",section_template:"Write the whole section"};const ft=t=>{return e=t.name,mt[e]??e.replace(/_/g," ").replace(/^./,t=>t.toUpperCase());var e};const gt=new Set([...pt.map(t=>t.name),...ut.map(t=>t.name),"type","key"]);class yt extends rt{constructor(){super(),this._asked=!1,this._providers=[],this._open=-1}setConfig(t){this._config={...t,plugins:[...t.plugins??[]]}}willUpdate(t){!this._asked&&t.has("hass")&&this.hass?.callWS&&(this._asked=!0,this._loadProviders())}async _loadProviders(){const t=this.hass?.callWS;if(t)try{const e=await t({type:"today_tomorrow/providers"});this._providers=e.providers??[]}catch(t){console.warn("today-tomorrow-card: could not list providers",t)}}get _plugins(){return this._config?.plugins??[]}_describe(t){return this._providers.find(e=>e.type===t)}_emit(t){this._config=t,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:t},bubbles:!0,composed:!0}))}_merged(t,e){const i={...t};for(const[t,o]of Object.entries(e))null==o||""===o?delete i[t]:i[t]=o;return i}_cardChanged(t){this._config&&(t.stopPropagation(),this._emit(this._merged(this._config,t.detail.value)))}_pluginChanged(t,e){if(!this._config)return;e.stopPropagation();const i=[...this._plugins];i[t]=this._merged(i[t],e.detail.value),this._emit({...this._config,plugins:i})}_typeChanged(t,e){if(!this._config)return;const i=e.target.value,o=[...this._plugins],n={type:i};for(const e of gt)"type"!==e&&e in o[t]&&(n[e]=o[t][e]);o[t]=n,this._emit({...this._config,plugins:o})}_move(t,e){if(!this._config)return;const i=[...this._plugins],o=t+e;o<0||o>=i.length||([i[t],i[o]]=[i[o],i[t]],this._open=o,this._emit({...this._config,plugins:i}))}_remove(t){if(!this._config)return;const e=this._plugins.filter((e,i)=>i!==t);this._open=-1,this._emit({...this._config,plugins:e})}_add(){if(!this._config)return;const t=this._providers[0]?.type??"calendar",e=[...this._plugins,{type:t}];this._open=e.length-1,this._emit({...this._config,plugins:e})}_extras(t,e){const i=new Set([...gt,...e.map(t=>t.name)]);return Object.keys(t).filter(t=>!i.has(t))}_form(t,e,i){return B`<ha-form
      .hass=${this.hass}
      .data=${e}
      .schema=${t}
      .computeLabel=${ft}
      @value-changed=${i}
    ></ha-form>`}_renderPlugin(t,e){const i=this._describe(t.type),o=(n=i,n?.options??[]);var n;const s=this._extras(t,o),r=this._open===e;return B`
      <div class="plugin ${r?"open":""}">
        <div class="plugin-head">
          <button
            class="disclose"
            @click=${()=>{this._open=r?-1:e}}
          >
            <ha-icon icon=${r?"mdi:chevron-down":"mdi:chevron-right"}></ha-icon>
            <span class="plugin-name">
              ${t.title??i?.title??t.type}
              <span class="plugin-type">${t.type}</span>
            </span>
          </button>
          <button
            class="icon"
            title="Move up"
            ?disabled=${0===e}
            @click=${()=>this._move(e,-1)}
          >
            <ha-icon icon="mdi:arrow-up"></ha-icon>
          </button>
          <button
            class="icon"
            title="Move down"
            ?disabled=${e===this._plugins.length-1}
            @click=${()=>this._move(e,1)}
          >
            <ha-icon icon="mdi:arrow-down"></ha-icon>
          </button>
          <button class="icon danger" title="Remove" @click=${()=>this._remove(e)}>
            <ha-icon icon="mdi:delete"></ha-icon>
          </button>
        </div>

        ${r?B`
              <div class="plugin-body">
                <label class="type">
                  <span>Type</span>
                  <select .value=${t.type} @change=${t=>this._typeChanged(e,t)}>
                    ${this._providers.map(e=>B`
                        <option value=${e.type} ?selected=${e.type===t.type}>
                          ${e.title} (${e.type})
                        </option>
                      `)}
                    ${this._describe(t.type)?q:B`<option value=${t.type} selected>
                          ${t.type} — not installed
                        </option>`}
                  </select>
                </label>

                ${o.length?this._form(o,t,t=>this._pluginChanged(e,t)):B`<p class="hint">
                      This provider describes no options, so set them in YAML.
                    </p>`}

                <details>
                  <summary>Appearance</summary>
                  ${this._form(pt,t,t=>this._pluginChanged(e,t))}
                </details>

                <details>
                  <summary>Templates</summary>
                  ${this._form(ut,t,t=>this._pluginChanged(e,t))}
                </details>

                ${s.length?B`<p class="hint">
                      Set in YAML and kept as it is:
                      ${s.map(t=>B`<code>${t}</code> `)}
                    </p>`:q}
              </div>
            `:q}
      </div>
    `}render(){return this._config?B`
      <div class="editor">
        ${this._form(dt,this._config,t=>this._cardChanged(t))}

        <details>
          <summary>Appearance for every section</summary>
          ${this._form(ht,this._config,t=>this._cardChanged(t))}
        </details>

        <h4>Sections <span class="count">${this._plugins.length}</span></h4>
        ${this._plugins.length?this._plugins.map((t,e)=>this._renderPlugin(t,e)):B`<p class="hint">No sections yet. Add one to see anything on the card.</p>`}

        <button class="add" @click=${()=>this._add()}>
          <ha-icon icon="mdi:plus"></ha-icon> Add a section
        </button>
      </div>
    `:B``}}function _t(t){const e=t.data?.other_timezone;return"string"==typeof e&&e?e:null}function bt(t,e){if(t.all_day||!t.start)return q;const{number:i,count:o}=function(t){const e=t.data?.day_count,i=t.data?.day_number;return{count:"number"==typeof e?e:1,number:"number"==typeof i?i:1}}(t);if(o>1&&i>1)return q;const n=e.formatTime(t.start),s=o>1||!t.end?null:e.formatTime(t.end),r=s&&s!==n?`${n} – ${s}`:n,a=_t(t);return a?B`<span class="when elsewhere" title="Booked at UTC${a}, shown in local time"
        >${r}</span
      >`:B`<span class="when">${r}</span>`}function vt(t){return t.icon?B`<ha-icon class="icon" .icon=${t.icon}></ha-icon>`:q}function $t(t,e){const i=function(t){return"boolean"==typeof t.data?.all_day}(t),o=["item","off"===t.state||t.placeholder?"muted":"",_t(t)?"elsewhere":"",i?"clickable":""].filter(Boolean).join(" "),n=B`
    ${vt(t)}
    ${function(t,e){const i=function(t,e){if(!0!==t.data?.tomorrow)return null;const i=t.data?.first_day;return"string"==typeof i&&i?e.dayLabel({...e.day,date:i,offset:e.day.offset+1,items:[]}):null}(t,e);return B`${i?B`<span class="badge next">${i}</span>`:q}${function(t){return!0===t.data?.all_day}(t)?B`<span class="badge all-day">All day</span>`:q}`}(t,e)}
    <span class="label">${t.label}</span>
    ${bt(t,e)}
    ${t.detail?B`<span class="detail">${t.detail}</span>`:q}
  `;if(!i)return B`<div class="${o}">${n}</div>`;const s=()=>e.openDetail(t);return B`
    <div
      class="${o}"
      role="button"
      tabindex="0"
      @click=${s}
      @keydown=${t=>{"Enter"!==t.key&&" "!==t.key||(t.preventDefault(),s())}}
    >
      ${n}
    </div>
  `}function wt(t,e){const i=t.data,o=Math.max(1,Math.trunc(i.step??1)),n=i.min??-365,s=i.max??365,r=0!==e.anchor,a=!0===i.show_today,l=(i.today_label??"").trim()||"Today",c=e.dayLabel(e.day),d=t=>1===o?`${t} day`:`${t} ${o} days`,h=()=>e.shift(-e.anchor),p=B`
    <div class="date-arrows">
      <button
        class="date-step"
        title=${d("Previous")}
        aria-label=${d("Previous")}
        ?disabled=${e.anchor-o<n}
        @click=${()=>e.shift(-o)}
      >
        <ha-icon icon="mdi:chevron-left"></ha-icon>
      </button>
      ${a?B`<button
            class="date-today"
            title="Back to today"
            ?disabled=${!r}
            @click=${h}
          >
            ${l}
          </button>`:q}
      <button
        class="date-step"
        title=${d("Next")}
        aria-label=${d("Next")}
        ?disabled=${e.anchor+o>s}
        @click=${()=>e.shift(o)}
      >
        <ha-icon icon="mdi:chevron-right"></ha-icon>
      </button>
    </div>
  `,u=!1===i.show_label||a&&!r?q:r&&!a?B`<button class="date-name" title="Back to today" @click=${h}>${c}</button>`:B`<span class="date-name">${c}</span>`;return"inline"===e.layout?B`${u}${p}`:B`<div class="date-nav">${u}${p}</div>`}yt.properties={hass:{attribute:!1},_config:{state:!0},_providers:{state:!0},_open:{state:!0}},yt.styles=s`
    .editor {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h4 {
      margin: 8px 0 0;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .count {
      font-weight: 400;
      color: var(--secondary-text-color);
    }
    .plugin {
      border: 1px solid var(--divider-color);
      border-radius: 8px;
      overflow: hidden;
    }
    .plugin-head {
      display: flex;
      align-items: center;
      gap: 4px;
      padding: 4px 4px 4px 0;
      background: var(--secondary-background-color);
    }
    .disclose {
      flex: 1;
      display: flex;
      align-items: center;
      gap: 6px;
      min-width: 0;
      text-align: left;
      background: none;
      border: 0;
      padding: 6px 8px;
      cursor: pointer;
      color: var(--primary-text-color);
      font: inherit;
    }
    .plugin-name {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .plugin-type {
      color: var(--secondary-text-color);
      font-size: 0.85em;
      margin-left: 6px;
    }
    .plugin-body {
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .type {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .type span {
      font-size: 0.85em;
      color: var(--secondary-text-color);
    }
    select {
      padding: 8px;
      border-radius: 4px;
      border: 1px solid var(--divider-color);
      background: var(--card-background-color);
      color: var(--primary-text-color);
      font: inherit;
    }
    button.icon {
      background: none;
      border: 0;
      cursor: pointer;
      color: var(--secondary-text-color);
      padding: 4px;
      border-radius: 4px;
    }
    button.icon:hover:not([disabled]) {
      color: var(--primary-text-color);
    }
    button.icon[disabled] {
      opacity: 0.3;
      cursor: default;
    }
    button.icon.danger:hover {
      color: var(--error-color);
    }
    button.add {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 10px;
      border: 1px dashed var(--divider-color);
      border-radius: 8px;
      background: none;
      color: var(--primary-color);
      cursor: pointer;
      font: inherit;
    }
    details summary {
      cursor: pointer;
      padding: 6px 0;
      color: var(--secondary-text-color);
      font-size: 0.9em;
    }
    .hint {
      margin: 0;
      color: var(--secondary-text-color);
      font-size: 0.9em;
    }
    code {
      background: var(--secondary-background-color);
      padding: 1px 4px;
      border-radius: 3px;
    }
  `,customElements.get("today-tomorrow-card-editor")||customElements.define("today-tomorrow-card-editor",yt);const xt="today-tomorrow-card";!function(t){for(const e of["calendar","template"])t.register({type:e,render:$t});t.register({type:"waste",render:(t,e)=>B`
      <div class="item bin ${"off"===t.state?"muted":""}">
        ${vt(t)}
        <span class="label">${t.label}</span>
        ${bt(t,e)}
      </div>
    `}),t.register({type:"date",render:wt}),t.register({type:"workday",render:t=>B`
      <div class="item workday ${"on"===t.state?"yes":"no"}">
        ${vt(t)}
        <span class="label">${t.label}</span>
      </div>
    `})}(ct());class At extends rt{constructor(){super(...arguments),this._anchor=0,this._reserve=()=>{for(const t of this.renderRoot.querySelectorAll(".inline")){const e=t.querySelector(":scope > .date-arrows");t.style.paddingInline=e?`${e.offsetWidth+12}px`:""}}}static getConfigElement(){return document.createElement("today-tomorrow-card-editor")}static getStubConfig(t){const e=Object.keys(t?.states??{}).find(t=>t.startsWith("calendar."));return{type:`custom:${xt}`,plugins:e?[{type:"calendar",entity:e}]:[]}}setConfig(t){if(!t||!Array.isArray(t.plugins))throw new Error('today-tomorrow-card needs a "plugins" list');for(const[e,i]of t.plugins.entries())if(!i||"string"!=typeof i.type||!i.type)throw new Error(`Plugin ${e+1} needs a "type"`);this._config=t,this._anchor=this._clamp(t.offset??0),this._subscribe()}connectedCallback(){var t;super.connectedCallback(),this._unwatchRegistry=(t=()=>this.requestUpdate(),lt.add(t),()=>lt.delete(t)),this._subscribe()}disconnectedCallback(){super.disconnectedCallback(),this._unwatchRegistry?.(),this._unwatchRegistry=void 0,this._sizes?.disconnect(),this._teardown()}willUpdate(t){t.has("hass")&&this._subscribe()}getCardSize(){return 1+(this._payload?.sections.length??this._config?.plugins.length??1)*(this._payload?.dates.length??this._config?.days??2)*.5}async _teardown(){const t=this._unsubscribe;if(this._unsubscribe=void 0,this._subscribedTo=void 0,t)try{await t()}catch{}}_subscribe(){if(!this.hass||!this._config||!this.isConnected)return;const t={type:"today_tomorrow/subscribe",plugins:this._config.plugins,days:this._config.days??2,offset:this._anchor},e=JSON.stringify(t);e!==this._subscribedTo&&(this._subscribedTo=e,(async()=>{const e=this._unsubscribe;this._unsubscribe=void 0;try{await(e?.())}catch{}try{this._unsubscribe=await this.hass.connection.subscribeMessage(t=>{this._payload=t,this._error=void 0,this.requestUpdate()},t)}catch(t){this._subscribedTo=void 0,this._error=t instanceof Error?t.message:"Could not reach the Today / Tomorrow integration. Is it set up?",this.requestUpdate()}})())}_clamp(t){return Math.max(-365,Math.min(365,Math.trunc(t)||0))}_shift(t){const e=this._clamp(this._anchor+t);e!==this._anchor&&(this._anchor=e,this._subscribe())}_distance(t){return t.offset+(this._payload?.anchor??this._anchor)}_dayLabel(t,e){if(-1===e)return"Yesterday";if(0===e)return"Today";if(1===e)return"Tomorrow";const i=this.hass?.locale.language,o=this.hass?.config.time_zone,n=new Date(`${t}T12:00:00`);if(Math.abs(e)<7)return new Intl.DateTimeFormat(i,{weekday:"long",timeZone:o}).format(n);const s=new Date(n);return s.setDate(s.getDate()-e),this._shortDate(n,s.getFullYear()!==n.getFullYear())}_shortDate(t,e,i="short"){const o=new Intl.DateTimeFormat(this.hass?.locale.language,{day:"numeric",month:i,year:e?"numeric":void 0,timeZone:this.hass?.config.time_zone}),n=this.hass?.locale.date_format;if("DMY"!==n&&"MDY"!==n&&"YMD"!==n)return o.format(t);const s={};for(const e of o.formatToParts(t))"literal"!==e.type&&(s[e.type]=e.value);const r=e?s.year:void 0;return"YMD"===n?[r,s.month,s.day].filter(Boolean).join(" "):"MDY"===n?`${s.month} ${s.day}${r?`, ${r}`:""}`:[s.day,s.month,r].filter(Boolean).join(" ")}_time(t){return new Intl.DateTimeFormat(this.hass?.locale.language,{hour:"numeric",minute:"2-digit",hour12:"language"===this.hass?.locale.time_format?void 0:"12"===this.hass?.locale.time_format,timeZone:this.hass?.config.time_zone}).format(new Date(t))}_longDate(t){return this._shortDate(new Date(`${t}T12:00:00`),!0,"long")}_whenInFull(t){const e=t.data??{},i="string"==typeof e.first_day?e.first_day:null,o="string"==typeof e.last_day?e.last_day:null;if(!i||!o)return"";const n=this._longDate(i),s=this._longDate(o);if(t.all_day)return i===o?n:`${n} - ${s}`;const r=t.start?this._time(t.start):"",a=t.end?this._time(t.end):"";return i!==o?`${n} at ${r} - ${s} at ${a}`:a&&a!==r?`${n} ${r} - ${a}`:`${n} ${r}`}_relative(t){const e=Date.parse(t);if(Number.isNaN(e))return null;const i=(e-Date.now())/1e3,o=new Intl.RelativeTimeFormat(this.hass?.locale.language,{numeric:"auto"}),n=[["year",31536e3],["month",2592e3],["week",604800],["day",86400],["hour",3600],["minute",60]];for(const[t,e]of n)if(Math.abs(i)>=e)return o.format(Math.trunc(i/e),t);return o.format(Math.trunc(i),"second")}_context(t,e,i){return{section:t,day:e,offset:e.offset,anchor:this._payload?.anchor??this._anchor,layout:i,dayLabel:t=>this._dayLabel(t.date,this._distance(t)),shift:t=>this._shift(t),openDetail:t=>{this._detail=t},formatTime:t=>this._time(t),formatDate:t=>this._shortDate(new Date(`${t}T12:00:00`),!1)}}_renderSection(t){const e=ct(),i=e.get(t.type),o="banner"===t.variant,n=t.show_empty??this._config?.show_empty??!0,s=t.show_day_labels??(!o&&this._config?.show_day_labels)??!0,r=t.show_title??(!o&&this._config?.show_title)??!0,a=t.show_icons??this._config?.show_icons??!0,l=t.layout??(o?"inline":this._config?.layout)??"rows",c=t.days.filter(t=>n||t.items.some(t=>!t.placeholder)),d=null!==t.text?""===t.text.trim():0===c.length;if(!t.error&&d)return q;const h=o=>{const n=this._context(t,o,l),s=a?o.items:o.items.map(t=>({...t,icon:null}));return s.length?s.map(t=>{const o=t.renderer?e.get(t.renderer):void 0;return((o??i)?.render??$t)(t,n)}):B`<div class="item empty">—</div>`},p=t=>s?B`<div class="day">${this._dayLabel(t.date,this._distance(t))}</div>`:q;let u;return u=t.error?B`<div class="section-error">
        <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
        <span>${t.error}</span>
      </div>`:null!==t.text?customElements.get("ha-markdown")?B`<ha-markdown class="text" .content=${t.text}></ha-markdown>`:B`<div class="text plain">${t.text}</div>`:"inline"===l?B`<div class="inline">
        ${c.map(t=>[p(t),h(t)])}
      </div>`:c.map(t=>B`
          <div class="row ${s?"":"no-days"}">
            ${p(t)}
            <div class="items">${h(t)}</div>
          </div>
        `),B`
      <div
        class="section ${o?"banner":""}"
        style=${o&&t.color?`--tt-banner: ${t.color}`:q}
      >
        ${r?B`<div class="section-title">
              ${t.icon?B`<ha-icon .icon=${t.icon}></ha-icon>`:q}
              <span>${t.title}</span>
            </div>`:q}
        ${u}
      </div>
    `}updated(){this._sizes?.disconnect();const t=this.renderRoot.querySelectorAll(".inline > .date-arrows");if(t.length){this._sizes??=new ResizeObserver(this._reserve);for(const e of t)this._sizes.observe(e)}this._reserve()}render(){return this._config?this._error?B`<ha-card .header=${this._config.title}>
        <div class="card-error">
          <ha-icon icon="mdi:alert-circle-outline"></ha-icon>
          <span>${this._error}</span>
        </div>
      </ha-card>`:this._payload?0===this._payload.sections.length?B`<ha-card .header=${this._config.title}>
        <div class="nothing">Nothing on</div>
      </ha-card>`:B`
      <ha-card .header=${this._config.title}>
        <div class="content">
          ${this._payload.sections.map(t=>this._renderSection(t))}
        </div>
      </ha-card>
      ${this._detail?this._renderDetail(this._detail):q}
    `:B`<ha-card .header=${this._config.title}>
        <div class="loading">Loading…</div>
      </ha-card>`:B`<ha-card></ha-card>`}_renderDetail(t){const e=t.data??{},i=()=>{this._detail=void 0},o="string"==typeof e.entity?e.entity:null,n=o?this.hass?.states[o]:void 0,s=o?"string"==typeof n?.attributes.friendly_name?n.attributes.friendly_name:o:null,r=n?.attributes.icon,a="on"===n?.state,l="string"==typeof r?r:a?"mdi:calendar-check":"mdi:calendar-blank",c="string"==typeof n?.last_changed?this._relative(n.last_changed):null,d="string"==typeof e.location?e.location:null,h="string"==typeof e.description?e.description:null,p="string"==typeof e.other_timezone?e.other_timezone:null,u="number"==typeof e.day_count?e.day_count:1,m="number"==typeof e.day_number?e.day_number:1;return B`
      <ha-dialog open hideActions .withoutHeader=${!0} @closed=${i} @cancel=${i}>
        <div class="event">
          <div class="event-head">
            <button class="event-close" title="Close" @click=${i}>
              <ha-icon icon="mdi:close"></ha-icon>
            </button>
            <h2>${t.label}</h2>
          </div>
          <div class="event-field">
            <ha-icon icon="mdi:calendar-clock"></ha-icon>
            <div class="event-value">
              <div>${this._whenInFull(t)}</div>
              ${u>1?B`<div class="event-note">Day ${m} of ${u}</div>`:q}
              ${p?B`<div class="event-note">
                    Booked at UTC${p}, shown in local time
                  </div>`:q}
              ${d?B`<div>${d}</div>`:q}
              ${h?B`<div class="event-description">
                    <ha-markdown .content=${h} breaks></ha-markdown>
                  </div>`:q}
            </div>
          </div>
          ${s?B`<div class="event-field event-source">
                <ha-icon class=${a?"running":q} icon=${l}></ha-icon>
                <div class="event-value">
                  <div>${s}</div>
                  ${c?B`<div class="event-note">${c}</div>`:q}
                </div>
              </div>`:q}
        </div>
      </ha-dialog>
    `}}At.properties={hass:{attribute:!1},_payload:{state:!0},_error:{state:!0},_anchor:{state:!0},_detail:{state:!0}},At.styles=s`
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
    .section.banner .item .badge {
      color: #fff;
      background: rgba(255, 255, 255, 0.22);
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
    /* An event opens a dialog; nothing else on the card does. Said with the
       pointer and a hover rather than anything drawn, so a day of events does
       not turn into a column of buttons. */
    .item.clickable {
      cursor: pointer;
      border-radius: 6px;
      margin: 0 -4px;
      padding: 0 4px;
    }
    .item.clickable:hover {
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--primary-text-color) 7%, transparent);
    }
    .item.clickable:focus-visible {
      outline: 2px solid var(--primary-color);
      outline-offset: 0;
    }

    .event {
      display: flex;
      flex-direction: column;
      gap: 12px;
      min-width: min(380px, 70vw);
    }
    .event-head {
      display: flex;
      align-items: flex-start;
      gap: 8px;
    }
    .event-head h2 {
      margin: 0;
      padding-top: 2px;
      font-size: 1.35em;
      font-weight: 400;
      line-height: 1.3;
      color: var(--primary-text-color);
    }
    .event-close {
      flex: 0 0 auto;
      background: none;
      border: 0;
      padding: 4px;
      cursor: pointer;
      color: var(--primary-text-color);
      border-radius: 50%;
      line-height: 0;
    }
    .event-close:hover {
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--primary-text-color) 10%, transparent);
    }
    /* An icon in a column of its own with everything it introduces stacked
       beside it, rather than a row per fact. Where the event is and what it
       says about itself belong to the time, and Home Assistant's own dialog
       keeps them under the one clock for that reason. */
    .event-field {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      color: var(--primary-text-color);
    }
    /* Full size and held well clear of the words, the way the icons in Home
       Assistant's own dialogs are: smaller and closer makes this look like a
       list of settings rather than one thing being described. */
    .event-field ha-icon {
      --mdc-icon-size: 24px;
      flex: 0 0 auto;
      color: var(--secondary-text-color);
    }
    .event-source {
      margin-top: 12px;
    }
    .event-source ha-icon.running {
      color: var(--state-calendar-on-color, var(--state-active-color));
    }
    /* The one place on the card where a long line wraps rather than being
       cut: a dialog opened to read the description has the room for it. */
    .event-value {
      min-width: 0;
      overflow-wrap: anywhere;
    }
    .event-note {
      color: var(--secondary-text-color);
    }
    .event-description {
      margin-top: 12px;
      color: var(--secondary-text-color);
    }

    .item.muted,
    .item.empty {
      color: var(--disabled-text-color);
    }
    /* type: calendar — an all-day event.

       The row has nothing in its time slot, which on its own reads as a time
       that went missing rather than an event that never had one. The badge
       says which, and sits before the label so the row is read in the order
       the fact matters: what kind of thing this is, then what it is.

       Tinted from the accent rather than filled with it: a day can hold
       several of these, and a row of solid chips would outshout the events
       themselves. color-mix follows a flat fallback, so a browser without it
       still gets a legible chip. */
    .item .badge {
      flex: 0 0 auto;
      font-size: 0.75em;
      line-height: 1.6;
      padding: 0 6px;
      border-radius: 999px;
      white-space: nowrap;
      color: var(--primary-color);
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--primary-color) 14%, transparent);
    }
    /* Carried in from the day after the card by tomorrow_before. Said in the
       quieter colour: it is borrowed rather than one of this day's own, and
       the accent is already spoken for by the all-day chip beside it. */
    .item .badge.next {
      color: var(--secondary-text-color);
      background: var(--secondary-background-color);
      background: color-mix(in srgb, var(--secondary-text-color) 14%, transparent);
    }
    /* An event its calendar stated in another timezone. The time drawn here is
       a converted one, which looks exactly like a local time and is the one
       thing on the row that cannot be taken at face value — so the time is
       what carries the mark, not the label. */
    .item.elsewhere .when {
      color: var(--warning-color);
      border-bottom: 1px dotted currentColor;
      cursor: help;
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
    /* type: date — the control for moving the card off today.

       In a column it is a line of its own: three columns with equal outer
       ones, so the arrows sit hard right where they are always in the same
       place and the day name is still centred on the row rather than pushed
       off by their width. */
    .date-nav {
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 8px;
      width: 100%;
    }
    .date-nav .date-name {
      grid-column: 2;
      justify-self: center;
    }
    .date-nav .date-arrows {
      grid-column: 3;
      justify-self: end;
    }
    /* On a line — a banner, or anything else grouped — it has company. The
       day name becomes an ordinary item and centres along with the rest of
       the sentence, while the arrows leave the flow for the right edge, so
       adding the control does not shove what it sits beside off centre. The
       padding is the room kept clear for them: a long line wraps rather than
       running underneath. Both rules are inside the same :has(), so a browser
       without it leaves the arrows in the flow instead of adrift. */
    .inline:has(> .date-arrows) {
      position: relative;
    }
    .inline:has(> .date-arrows) > .date-arrows {
      white-space: nowrap;
      position: absolute;
      inset-inline-end: 0;
      top: 50%;
      transform: translateY(-50%);
    }
    .date-name {
      font-size: 0.9em;
      color: var(--secondary-text-color);
      white-space: nowrap;
    }
    .date-arrows {
      display: flex;
      align-items: center;
      gap: 2px;
    }
    .date-nav button,
    .date-arrows button {
      font: inherit;
      color: inherit;
      background: none;
      border: 0;
      margin: 0;
      padding: 0;
      display: inline-flex;
      align-items: center;
      cursor: pointer;
      border-radius: 50%;
    }
    /* Underlined rather than given a border: it only becomes a button once
       the card is off today, and a box appearing around the day name would be
       a bigger change than the thing it is announcing. */
    button.date-name {
      text-decoration: underline dotted;
      text-underline-offset: 3px;
    }
    .date-arrows .date-step {
      --mdc-icon-size: 20px;
      padding: 2px;
    }
    /* A word, so it says what it does without being discovered. Padded into a
       pill rather than left as bare text, which is what stops it reading as
       the label for the arrow beside it. */
    .date-arrows .date-today {
      font-size: 0.9em;
      color: var(--secondary-text-color);
      border-radius: 12px;
      padding: 1px 8px;
      white-space: nowrap;
    }
    .date-nav button:hover:not(:disabled),
    .date-arrows button:hover:not(:disabled) {
      color: var(--primary-text-color);
    }
    .date-arrows .date-today:hover:not(:disabled) {
      background: var(--divider-color);
    }
    .date-nav button:disabled,
    .date-arrows button:disabled {
      color: var(--disabled-text-color);
      cursor: default;
    }
    .section.banner .date-name,
    .section.banner .date-nav button,
    .section.banner .date-arrows button {
      color: #fff;
    }
    .section.banner .date-arrows .date-today:hover:not(:disabled) {
      background: rgba(255, 255, 255, 0.2);
    }
    .section.banner .date-nav button:disabled,
    .section.banner .date-arrows button:disabled {
      color: rgba(255, 255, 255, 0.5);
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
  `,customElements.get(xt)||customElements.define(xt,At),window.customCards=window.customCards||[],window.customCards.some(t=>t.type===xt)||window.customCards.push({type:xt,name:"Today / Tomorrow",description:"What is on today and tomorrow, from calendars, bins, workdays and templates.",preview:!0,documentationURL:"https://github.com/gheydon/ha-today-tomorrow"});export{At as TodayTomorrowCard};
