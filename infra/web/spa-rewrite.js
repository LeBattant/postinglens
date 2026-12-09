// CloudFront Function (viewer request) for the frontend distribution, infra/README.md step 12.
//
// The app's pages are client-side routes (/postings/123): the bucket has no file there. A path
// whose last segment has no extension is a page, so it gets the app's index.html; a path with
// one (/assets/index-abc.js) is a file and goes to the bucket as it is, so a missing asset is a
// real 404 instead of a page of HTML. cloudfront-js-2.0 runtime.
function handler(event) {
  var request = event.request;
  var uri = request.uri;
  if (uri.lastIndexOf(".") <= uri.lastIndexOf("/")) {
    request.uri = "/index.html";
  }
  return request;
}
